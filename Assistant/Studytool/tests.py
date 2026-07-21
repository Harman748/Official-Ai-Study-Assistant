from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Flashcard, QuizQuestion, Score, Topic


class StudyToolFlowTests(TestCase):
    def test_home_page_is_accessible(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)

    def test_topic_search_page_is_accessible(self):
        user = User.objects.create_user(username='student5', password='StrongPass123')
        self.client.force_login(user)
        response = self.client.get(reverse('topic_search'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Topic Search')

    def test_topic_search_page_has_simple_topic_form(self):
        user = User.objects.create_user(username='student6', password='StrongPass123')
        self.client.force_login(user)
        response = self.client.get(reverse('topic_search'))
        self.assertContains(response, 'name="topic"')
        self.assertContains(response, 'type="submit"')

    def test_signup_creates_user_and_redirects_to_dashboard(self):
        response = self.client.post(reverse('signup'), {
            'username': 'student1',
            'email': 'student1@example.com',
            'password1': 'StrongPass123',
            'password2': 'StrongPass123',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username='student1').exists())

    def test_authenticated_user_can_view_dashboard(self):
        user = User.objects.create_user(username='student2', password='StrongPass123')
        self.client.force_login(user)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dashboard')

    def test_login_redirects_to_dashboard(self):
        user = User.objects.create_user(username='student4', password='StrongPass123')
        response = self.client.post(reverse('login'), {
            'username': 'student4',
            'password': 'StrongPass123',
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('dashboard'))

    def test_quiz_submission_creates_score(self):
        user = User.objects.create_user(username='student3', password='StrongPass123')
        topic = Topic.objects.create(name='Django Basics', description='Intro to Django')
        question = QuizQuestion.objects.create(topic=topic, question='What is Django?', correct_answer='Framework')
        self.client.force_login(user)

        response = self.client.post(reverse('quiz', args=[topic.pk]), {
            f'answer_{question.pk}': 'Framework',
        })

        self.assertEqual(response.status_code, 302)
        self.assertTrue(Score.objects.filter(user=user, topic=topic).exists())
