from django.db import migrations


def add_sample_quiz_questions(apps, schema_editor):
    Topic = apps.get_model('Studytool', 'Topic')
    QuizQuestion = apps.get_model('Studytool', 'QuizQuestion')

    question_map = {
        'Django Basics': [
            ('What framework is Django?', 'Framework'),
            ('What does MTV stand for?', 'Model, Template, View'),
        ],
        'Python Fundamentals': [
            ('What is a variable used for?', 'Store data'),
            ('What is a list?', 'Ordered collection'),
        ],
        'Study Skills': [
            ('What is active recall?', 'Remembering without notes'),
            ('Why is spaced repetition useful?', 'Strengthens memory'),
        ],
    }

    for topic_name, questions in question_map.items():
        topic = Topic.objects.filter(name=topic_name).first()
        if topic:
            for question_text, correct_answer in questions:
                QuizQuestion.objects.get_or_create(
                    topic=topic,
                    question=question_text,
                    defaults={'correct_answer': correct_answer},
                )


def reverse_sample_quiz_questions(apps, schema_editor):
    QuizQuestion = apps.get_model('Studytool', 'QuizQuestion')
    QuizQuestion.objects.filter(
        question__in=[
            'What framework is Django?',
            'What does MTV stand for?',
            'What is a variable used for?',
            'What is a list?',
            'What is active recall?',
            'Why is spaced repetition useful?',
        ]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('Studytool', '0002_sample_data'),
    ]

    operations = [
        migrations.RunPython(add_sample_quiz_questions, reverse_sample_quiz_questions),
    ]
