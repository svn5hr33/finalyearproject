from django.contrib import admin

from .models import Course, Room, StudentGroup, Teacher, TeachingAssignment, TimeSlot

admin.site.register([Teacher, Room, StudentGroup, Course, TimeSlot, TeachingAssignment])
