import logging

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .ai_service import check_answer_semantic, generate_flashcards, generate_quiz_questions
from .models import Flashcard, QuizQuestion, Score, ScoreDetail, Topic

logger = logging.getLogger(__name__)


# ─────────────────────────── Public views ────────────────────────────

def home(request):
    return render(request, 'home.html')


def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'signup.html', {'form': form})


# ─────────────────────────── Dashboard ───────────────────────────────

@login_required
def dashboard(request):
    # Show topics created by this user (or all topics as fallback)
    topics = Topic.objects.filter(created_by=request.user).order_by('-id')
    if not topics.exists():
        topics = Topic.objects.all().order_by('-id')

    recent_scores = (
        Score.objects.filter(user=request.user)
        .select_related('topic')
        .order_by('-created_at')[:6]
    )
    return render(request, 'dashboard.html', {
        'topics': topics,
        'recent_scores': recent_scores,
    })


# ─────────────────────────── Topic Search + AI Generation ────────────

@login_required
def topic_search(request):
    error = None

    if request.method == 'POST':
        topic_name = request.POST.get('topic', '').strip()
        if not topic_name:
            error = "Please enter a topic name."
        else:
            try:
                # Create or reuse topic
                topic, created = Topic.objects.get_or_create(
                    name__iexact=topic_name,
                    defaults={'name': topic_name, 'created_by': request.user, 'description': ''}
                )

                # If not freshly created, assign owner if missing
                if not created:
                    if topic.created_by is None:
                        topic.created_by = request.user
                        topic.save(update_fields=['created_by'])

                # Always regenerate content so the topic stays fresh
                # Delete old flashcards + quiz questions first
                topic.flashcards.all().delete()
                topic.quiz_questions.all().delete()

                # ── Generate flashcards via Gemini ──
                flashcard_data = generate_flashcards(topic_name)
                for fc in flashcard_data:
                    Flashcard.objects.create(
                        topic=topic,
                        question=fc.get('question', ''),
                        answer=fc.get('answer', ''),
                    )

                # ── Generate quiz questions via Gemini ──
                quiz_data = generate_quiz_questions(topic_name)
                for q in quiz_data:
                    QuizQuestion.objects.create(
                        topic=topic,
                        question=q.get('question', ''),
                        correct_answer=q.get('correct_answer', ''),
                        subtopic=q.get('subtopic', ''),
                    )

                # Redirect straight to flashcards page
                return redirect('flashcards', topic_id=topic.pk)

            except Exception as exc:
                logger.exception("Gemini generation failed for topic '%s'", topic_name)
                error = (
                    "AI generation failed. Please check your Gemini API key in settings.py "
                    f"and try again. Error: {exc}"
                )

    return render(request, 'topic_search.html', {'error': error})


# ─────────────────────────── Flashcards ──────────────────────────────

@login_required
def flashcards(request, topic_id):
    topic = get_object_or_404(Topic, pk=topic_id)
    cards = topic.flashcards.all()
    return render(request, 'flashcards.html', {'topic': topic, 'cards': cards})


# ─────────────────────────── Quiz ────────────────────────────────────

@login_required
def quiz(request, topic_id):
    topic = get_object_or_404(Topic, pk=topic_id)
    questions = list(topic.quiz_questions.all()[:10])

    if request.method == 'POST':
        correct_count = 0
        total = len(questions)

        # Create Score record first
        score_pct = 0
        score_obj = Score.objects.create(user=request.user, topic=topic, score=0)

        # Evaluate each answer semantically via Gemini AI
        for question in questions:
            submitted = request.POST.get(f'answer_{question.pk}', '').strip()

            # ── Semantic / AI evaluation ──
            eval_result = check_answer_semantic(
                question=question.question,
                correct_answer=question.correct_answer,
                student_answer=submitted,
            )
            is_correct = eval_result['is_correct']
            ai_feedback = eval_result.get('feedback', '')

            if is_correct:
                correct_count += 1

            ScoreDetail.objects.create(
                score=score_obj,
                question=question,
                user_answer=submitted,
                is_correct=is_correct,
                ai_feedback=ai_feedback,
            )

        score_pct = int(round((correct_count / total) * 100)) if total else 0
        score_obj.score = score_pct
        score_obj.save(update_fields=['score'])

        return redirect('results', topic_id=topic.pk)

    return render(request, 'quiz.html', {'topic': topic, 'questions': questions})


# ─────────────────────────── Results ─────────────────────────────────

@login_required
def results(request, topic_id):
    topic = get_object_or_404(Topic, pk=topic_id)
    latest_score = (
        Score.objects.filter(user=request.user, topic=topic)
        .order_by('-created_at')
        .first()
    )

    strong_items = []
    weak_items = []

    if latest_score:
        details = (
            latest_score.details
            .select_related('question')
            .all()
        )
        for detail in details:
            entry = {
                'subtopic': detail.question.subtopic or detail.question.question[:40],
                'question': detail.question.question,
                'correct_answer': detail.question.correct_answer,
                'user_answer': detail.user_answer,
                'ai_feedback': detail.ai_feedback,
            }
            if detail.is_correct:
                strong_items.append(entry)
            else:
                weak_items.append(entry)

    return render(request, 'results.html', {
        'topic': topic,
        'latest_score': latest_score,
        'strong_items': strong_items,
        'weak_items': weak_items,
    })
