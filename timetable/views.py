"""CRUD pages.

Each resource (teacher, room, ...) has a small mixin describing it. The four
Resource*View classes hold the shared list/create/update/delete behaviour.
"""
from django.contrib import messages
from django.db.models import ProtectedError
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView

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
            {
                'object': obj,
                'cells': [self.get_cell(obj, attr) for _, attr in self.columns],
                'update_url': reverse(f'{self.url_name}_update', args=[obj.pk]),
                'delete_url': reverse(f'{self.url_name}_delete', args=[obj.pk]),
            }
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


class ResourceUpdateView(SaveMessageMixin, ResourceMixin, UpdateView):
    template_name = 'timetable/form.html'


class ResourceDeleteView(ResourceMixin, DeleteView):
    template_name = 'timetable/confirm_delete.html'

    def form_valid(self, form):
        try:
            self.object.delete()
        except ProtectedError:
            messages.error(
                self.request,
                f'Cannot delete "{self.object}" because a teaching assignment uses it. '
                'Delete or change that assignment first.',
            )
        else:
            messages.success(self.request, f'{self.singular} deleted.')
        return redirect(self.get_success_url())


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


class TeacherUpdateView(TeacherMixin, ResourceUpdateView):
    fields = ['name', 'email']


class TeacherDeleteView(TeacherMixin, ResourceDeleteView):
    pass


# Rooms

class RoomMixin:
    model = Room
    url_name, singular, plural = 'room', 'Room', 'Rooms'


class RoomListView(RoomMixin, ResourceListView):
    columns = [('Name', 'name'), ('Capacity', 'capacity')]


class RoomCreateView(RoomMixin, ResourceCreateView):
    fields = ['name', 'capacity']


class RoomUpdateView(RoomMixin, ResourceUpdateView):
    fields = ['name', 'capacity']


class RoomDeleteView(RoomMixin, ResourceDeleteView):
    pass


# Student groups

class StudentGroupMixin:
    model = StudentGroup
    url_name, singular, plural = 'group', 'Student group', 'Student groups'


class StudentGroupListView(StudentGroupMixin, ResourceListView):
    columns = [('Name', 'name'), ('Students', 'size')]


class StudentGroupCreateView(StudentGroupMixin, ResourceCreateView):
    fields = ['name', 'size']


class StudentGroupUpdateView(StudentGroupMixin, ResourceUpdateView):
    fields = ['name', 'size']


class StudentGroupDeleteView(StudentGroupMixin, ResourceDeleteView):
    pass


# Courses

class CourseMixin:
    model = Course
    url_name, singular, plural = 'course', 'Course', 'Courses'


class CourseListView(CourseMixin, ResourceListView):
    columns = [('Code', 'code'), ('Name', 'name')]


class CourseCreateView(CourseMixin, ResourceCreateView):
    fields = ['code', 'name']


class CourseUpdateView(CourseMixin, ResourceUpdateView):
    fields = ['code', 'name']


class CourseDeleteView(CourseMixin, ResourceDeleteView):
    pass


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


class TimeSlotUpdateView(TimeSlotMixin, ResourceUpdateView):
    form_class = TimeSlotForm


class TimeSlotDeleteView(TimeSlotMixin, ResourceDeleteView):
    pass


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


class AssignmentUpdateView(AssignmentMixin, ResourceUpdateView):
    fields = ['course', 'student_group', 'teacher', 'classes_per_week']


class AssignmentDeleteView(AssignmentMixin, ResourceDeleteView):
    pass
