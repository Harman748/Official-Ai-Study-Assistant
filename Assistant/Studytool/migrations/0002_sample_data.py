from django.db import migrations


def add_sample_data(apps, schema_editor):
    Topic = apps.get_model('Studytool', 'Topic')
    Flashcard = apps.get_model('Studytool', 'Flashcard')
    QuizQuestion = apps.get_model('Studytool', 'QuizQuestion')

    topics = [
        ('Django Basics', 'Core concepts of Django web development.'),
        ('Python Fundamentals', 'Helpful basics for Python programming.'),
        ('Study Skills', 'Methods to improve study habits and retention.'),
    ]

    for name, description in topics:
        topic, created = Topic.objects.get_or_create(name=name, defaults={'description': description})
        if topic.name == 'Django Basics':
            flashcards = [
                ('What is Django?', 'A high-level Python web framework.'),
                ('What does MTV mean in Django?', 'Model, Template, View.'),
                ('What is a URL pattern?', 'A mapping that routes requests to views.'),
            ]
            questions = [
                ('What framework is Django?', 'Framework'),
                ('What does MTV stand for?', 'Model, Template, View'),
            ]
        elif topic.name == 'Python Fundamentals':
            flashcards = [
                ('What is a variable?', 'A named storage location for data.'),
                ('What is a list?', 'An ordered collection of items.'),
                ('What is a function?', 'A reusable block of code.'),
            ]
            questions = [
                ('What is a variable used for?', 'Store data'),
                ('What is a list?', 'Ordered collection'),
            ]
        else:
            flashcards = [
                ('What is active recall?', 'Retrieving information from memory without looking at notes.'),
                ('Why is spaced repetition useful?', 'It helps strengthen memory over time.'),
                ('What is a study schedule?', 'A plan that allocates time for each subject.'),
            ]
            questions = [
                ('What is active recall?', 'Remembering without notes'),
                ('Why is spaced repetition useful?', 'Strengthens memory'),
            ]

        for question, answer in flashcards:
            Flashcard.objects.get_or_create(topic=topic, question=question, defaults={'answer': answer})

        for question, correct_answer in questions:
            QuizQuestion.objects.get_or_create(topic=topic, question=question, defaults={'correct_answer': correct_answer})


def reverse_sample_data(apps, schema_editor):
    Topic = apps.get_model('Studytool', 'Topic')
    Topic.objects.filter(name__in=['Django Basics', 'Python Fundamentals', 'Study Skills']).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('Studytool', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(add_sample_data, reverse_sample_data),
    ]
