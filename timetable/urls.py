from django.urls import path

from . import views

urlpatterns = [
    path('', views.DashboardView.as_view(), name='dashboard'),

    path('teachers/', views.TeacherListView.as_view(), name='teacher_list'),
    path('teachers/add/', views.TeacherCreateView.as_view(), name='teacher_create'),

    path('rooms/', views.RoomListView.as_view(), name='room_list'),
    path('rooms/add/', views.RoomCreateView.as_view(), name='room_create'),

    path('groups/', views.StudentGroupListView.as_view(), name='group_list'),
    path('groups/add/', views.StudentGroupCreateView.as_view(), name='group_create'),

    path('courses/', views.CourseListView.as_view(), name='course_list'),
    path('courses/add/', views.CourseCreateView.as_view(), name='course_create'),

    path('timeslots/', views.TimeSlotListView.as_view(), name='timeslot_list'),
    path('timeslots/add/', views.TimeSlotCreateView.as_view(), name='timeslot_create'),

    path('assignments/', views.AssignmentListView.as_view(), name='assignment_list'),
    path('assignments/add/', views.AssignmentCreateView.as_view(), name='assignment_create'),
]
