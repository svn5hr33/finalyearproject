from datetime import time

from django.test import TestCase
from django.urls import reverse

from .models import Course, Room, StudentGroup, Teacher, TeachingAssignment, TimeSlot


class CreateReadTests(TestCase):
    """Create and list every resource through its web pages."""

    def setUp(self):
        self.teacher = Teacher.objects.create(name='Base Teacher', email='base@example.com')
        self.group = StudentGroup.objects.create(name='Base Group', size=30)
        self.course = Course.objects.create(code='BASE1', name='Base Course')

    def check_create_and_list(self, name, model, data, expected):
        list_url = reverse(f'{name}_list')
        existing = set(model.objects.values_list('pk', flat=True))

        self.assertEqual(self.client.get(reverse(f'{name}_create')).status_code, 200)
        self.assertRedirects(self.client.post(reverse(f'{name}_create'), data), list_url)
        obj = model.objects.exclude(pk__in=existing).get()

        self.assertContains(self.client.get(list_url), expected)
        self.assertEqual(model.objects.filter(pk=obj.pk).count(), 1)

    def test_teacher(self):
        self.check_create_and_list('teacher', Teacher, {'name': 'A', 'email': 'a@example.com'}, 'a@example.com')

    def test_room(self):
        self.check_create_and_list('room', Room, {'name': 'R1', 'capacity': 40}, 'R1')

    def test_group(self):
        self.check_create_and_list('group', StudentGroup, {'name': 'G1', 'size': 25}, 'G1')

    def test_course(self):
        self.check_create_and_list('course', Course, {'code': 'C1', 'name': 'Maths'}, 'Maths')

    def test_timeslot(self):
        data = {'day': 1, 'start_time': '09:00', 'end_time': '10:00'}
        self.check_create_and_list('timeslot', TimeSlot, data, 'Monday')

    def test_assignment(self):
        data = {'course': self.course.pk, 'student_group': self.group.pk,
                'teacher': self.teacher.pk, 'classes_per_week': 2}
        self.check_create_and_list('assignment', TeachingAssignment, data, 'BASE1')

    def test_dashboard(self):
        self.assertContains(self.client.get(reverse('dashboard')), 'Teaching assignments')


class ValidationTests(TestCase):
    def test_room_needs_at_least_one_seat(self):
        self.client.post(reverse('room_create'), {'name': 'R1', 'capacity': 0})
        self.assertFalse(Room.objects.exists())

    def test_timeslot_rules(self):
        TimeSlot.objects.create(day=1, start_time=time(9), end_time=time(10))
        url = reverse('timeslot_create')
        response = self.client.post(url, {'day': 1, 'start_time': '09:30', 'end_time': '10:30'})
        self.assertContains(response, 'overlaps')
        response = self.client.post(url, {'day': 1, 'start_time': '12:00', 'end_time': '11:00'})
        self.assertContains(response, 'End time must be after')
        # Back-to-back slots, and the same time on another day, are allowed.
        self.client.post(url, {'day': 1, 'start_time': '10:00', 'end_time': '11:00'})
        self.client.post(url, {'day': 2, 'start_time': '09:00', 'end_time': '10:00'})
        self.assertEqual(TimeSlot.objects.count(), 3)

    def test_duplicate_assignment(self):
        teacher = Teacher.objects.create(name='T', email='t@example.com')
        group = StudentGroup.objects.create(name='G', size=30)
        course = Course.objects.create(code='C', name='Course')
        TeachingAssignment.objects.create(course=course, student_group=group, teacher=teacher)

        response = self.client.post(reverse('assignment_create'), {
            'course': course.pk, 'student_group': group.pk,
            'teacher': teacher.pk, 'classes_per_week': 1})
        self.assertContains(response, 'already has a teacher')
