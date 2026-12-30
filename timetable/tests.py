from datetime import time

from django.test import TestCase
from django.urls import reverse

from .models import Course, Room, StudentGroup, Teacher, TeachingAssignment, TimeSlot


class CrudTests(TestCase):
    """Create, list, edit and delete every resource through its web pages."""

    def setUp(self):
        self.teacher = Teacher.objects.create(name='Base Teacher', email='base@example.com')
        self.group = StudentGroup.objects.create(name='Base Group', size=30)
        self.course = Course.objects.create(code='BASE1', name='Base Course')

    def check_crud(self, name, model, data, changed_field, changed_value):
        list_url = reverse(f'{name}_list')
        existing = set(model.objects.values_list('pk', flat=True))

        self.assertEqual(self.client.get(reverse(f'{name}_create')).status_code, 200)
        self.assertRedirects(self.client.post(reverse(f'{name}_create'), data), list_url)
        obj = model.objects.exclude(pk__in=existing).get()

        update_url = reverse(f'{name}_update', args=[obj.pk])
        self.assertContains(self.client.get(list_url), update_url)
        self.assertEqual(self.client.get(update_url).status_code, 200)
        self.assertRedirects(
            self.client.post(update_url, {**data, changed_field: changed_value}), list_url)
        obj.refresh_from_db()
        self.assertEqual(getattr(obj, changed_field), changed_value)

        delete_url = reverse(f'{name}_delete', args=[obj.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 200)
        self.assertTrue(model.objects.filter(pk=obj.pk).exists())
        self.assertRedirects(self.client.post(delete_url), list_url)
        self.assertFalse(model.objects.filter(pk=obj.pk).exists())

    def test_teacher(self):
        self.check_crud('teacher', Teacher, {'name': 'A', 'email': 'a@example.com'}, 'name', 'B')

    def test_room(self):
        self.check_crud('room', Room, {'name': 'R1', 'capacity': 40}, 'capacity', 50)

    def test_group(self):
        self.check_crud('group', StudentGroup, {'name': 'G1', 'size': 25}, 'size', 28)

    def test_course(self):
        self.check_crud('course', Course, {'code': 'C1', 'name': 'Maths'}, 'name', 'Physics')

    def test_timeslot(self):
        data = {'day': 1, 'start_time': '09:00', 'end_time': '10:00'}
        self.check_crud('timeslot', TimeSlot, data, 'day', 2)

    def test_assignment(self):
        data = {'course': self.course.pk, 'student_group': self.group.pk,
                'teacher': self.teacher.pk, 'classes_per_week': 2}
        self.check_crud('assignment', TeachingAssignment, data, 'classes_per_week', 3)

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

    def test_duplicate_assignment_and_protected_delete(self):
        teacher = Teacher.objects.create(name='T', email='t@example.com')
        group = StudentGroup.objects.create(name='G', size=30)
        course = Course.objects.create(code='C', name='Course')
        TeachingAssignment.objects.create(course=course, student_group=group, teacher=teacher)

        response = self.client.post(reverse('assignment_create'), {
            'course': course.pk, 'student_group': group.pk,
            'teacher': teacher.pk, 'classes_per_week': 1})
        self.assertContains(response, 'already has a teacher')

        response = self.client.post(reverse('teacher_delete', args=[teacher.pk]), follow=True)
        self.assertContains(response, 'Cannot delete')
        self.assertTrue(Teacher.objects.filter(pk=teacher.pk).exists())
