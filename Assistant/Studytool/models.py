from django.contrib.auth.models import User
from django.db import models


class Topic(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(
        User, related_name='topics', on_delete=models.SET_NULL, null=True, blank=True
    )

    def __str__(self):
        return self.name


class Flashcard(models.Model):
    topic = models.ForeignKey(Topic, related_name='flashcards', on_delete=models.CASCADE)
    question = models.CharField(max_length=500)
    answer = models.TextField()

    def __str__(self):
        return self.question


class QuizQuestion(models.Model):
    topic = models.ForeignKey(Topic, related_name='quiz_questions', on_delete=models.CASCADE)
    question = models.CharField(max_length=500)
    correct_answer = models.CharField(max_length=500)
    subtopic = models.CharField(max_length=200, blank=True, default='')

    def __str__(self):
        return self.question


class Score(models.Model):
    user = models.ForeignKey(User, related_name='scores', on_delete=models.CASCADE)
    topic = models.ForeignKey(Topic, related_name='scores', on_delete=models.CASCADE)
    score = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.topic.name} - {self.score}"


class ScoreDetail(models.Model):
    """Stores per-question result for weak/strong subtopic analysis."""
    score = models.ForeignKey(Score, related_name='details', on_delete=models.CASCADE)
    question = models.ForeignKey(QuizQuestion, on_delete=models.CASCADE)
    user_answer = models.CharField(max_length=500, blank=True, default='')
    is_correct = models.BooleanField(default=False)
    ai_feedback = models.CharField(max_length=300, blank=True, default='')

    def __str__(self):
        status = "✓" if self.is_correct else "✗"
        return f"{status} {self.question.question[:50]}"
