"""Create and read pages.

Each resource (teacher, room, ...) has a small mixin describing it. The
Resource*View classes hold the shared list and create behaviour.
"""
from django.contrib import messages
from django.urls import reverse
from django.views.generic import CreateView, ListView, TemplateView

from .forms import TimeSlotForm
from .models import Course, Room, StudentGroup, Teacher, TeachingAssignment, TimeSlot


class ResourceMixin:
    url_name = ''   # used to build URL names, e.g. 'teacher' -> 'teacher_list'
    singular = ''
    plural = ''

    def get_success_url(self):
        return reverse(f'{self.url_name}_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['singular'] = self.singular
        context['plural'] = self.plural
        context['list_url'] = reverse(f'{self.url_name}_list')
        return context


class ResourceListView(ResourceMixin, ListView):
    template_name = 'timetable/list.html'
    columns = []    # (heading, attribute or method name) pairs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['create_url'] = reverse(f'{self.url_name}_create')
        context['headings'] = [heading for heading, _ in self.columns]
        context['rows'] = [
            [self.get_cell(obj, attr) for _, attr in self.columns]
            for obj in context['object_list']
        ]
        return context

    def get_cell(self, obj, attr):
        value = getattr(obj, attr)
        if callable(value):
            value = value()
        if isinstance(value, bool):
            value = 'Yes' if value else 'No'
        return value


class SaveMessageMixin:
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'{self.singular} saved.')
        return response


class ResourceCreateView(SaveMessageMixin, ResourceMixin, CreateView):
    template_name = 'timetable/form.html'


class DashboardView(TemplateView):
    template_name = 'timetable/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['resources'] = [
            {
                'name': view.plural,
                'count': view.model.objects.count(),
                'url': reverse(f'{view.url_name}_list'),
            }
            for view in [
                TeacherListView, RoomListView, StudentGroupListView,
                CourseListView, TimeSlotListView, AssignmentListView,
            ]
        ]
        return context


# Teachers

class TeacherMixin:
    model = Teacher
    url_name, singular, plural = 'teacher', 'Teacher', 'Teachers'


class TeacherListView(TeacherMixin, ResourceListView):
    columns = [('Name', 'name'), ('Email', 'email')]


class TeacherCreateView(TeacherMixin, ResourceCreateView):
    fields = ['name', 'email']


# Rooms

class RoomMixin:
    model = Room
    url_name, singular, plural = 'room', 'Room', 'Rooms'


class RoomListView(RoomMixin, ResourceListView):
    columns = [('Name', 'name'), ('Capacity', 'capacity')]


class RoomCreateView(RoomMixin, ResourceCreateView):
    fields = ['name', 'capacity']


# Student groups

class StudentGroupMixin:
    model = StudentGroup
    url_name, singular, plural = 'group', 'Student group', 'Student groups'


class StudentGroupListView(StudentGroupMixin, ResourceListView):
    columns = [('Name', 'name'), ('Students', 'size')]


class StudentGroupCreateView(StudentGroupMixin, ResourceCreateView):
    fields = ['name', 'size']


# Courses

class CourseMixin:
    model = Course
    url_name, singular, plural = 'course', 'Course', 'Courses'


class CourseListView(CourseMixin, ResourceListView):
    columns = [('Code', 'code'), ('Name', 'name')]


class CourseCreateView(CourseMixin, ResourceCreateView):
    fields = ['code', 'name']


# Time slots

class TimeSlotMixin:
    model = TimeSlot
    url_name, singular, plural = 'timeslot', 'Time slot', 'Time slots'


class TimeSlotListView(TimeSlotMixin, ResourceListView):
    columns = [
        ('Day', 'get_day_display'), ('Start', 'start_time'),
        ('End', 'end_time'), ('Break', 'is_break'),
    ]


class TimeSlotCreateView(TimeSlotMixin, ResourceCreateView):
    form_class = TimeSlotForm


# Teaching assignments

class AssignmentMixin:
    model = TeachingAssignment
    url_name, singular, plural = 'assignment', 'Teaching assignment', 'Teaching assignments'


class AssignmentListView(AssignmentMixin, ResourceListView):
    queryset = TeachingAssignment.objects.select_related('course', 'student_group', 'teacher')
    columns = [
        ('Course', 'course'), ('Group', 'student_group'),
        ('Teacher', 'teacher'), ('Classes per week', 'classes_per_week'),
    ]


class AssignmentCreateView(AssignmentMixin, ResourceCreateView):
    fields = ['course', 'student_group', 'teacher', 'classes_per_week']
