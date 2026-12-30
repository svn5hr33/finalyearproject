from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Teacher(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Room(models.Model):
    name = models.CharField(max_length=50, unique=True)
    capacity = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.capacity} seats)'


class StudentGroup(models.Model):
    name = models.CharField(max_length=50, unique=True)
    size = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Course(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)

    class Meta:
        ordering = ['code']

    def __str__(self):
        return f'{self.code} - {self.name}'


class TimeSlot(models.Model):
    class Day(models.IntegerChoices):
        SUNDAY = 0, 'Sunday'
        MONDAY = 1, 'Monday'
        TUESDAY = 2, 'Tuesday'
        WEDNESDAY = 3, 'Wednesday'
        THURSDAY = 4, 'Thursday'
        FRIDAY = 5, 'Friday'
        SATURDAY = 6, 'Saturday'

    day = models.PositiveSmallIntegerField(choices=Day.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_break = models.BooleanField(
        'break', default=False,
        help_text='Tick for lunch or other breaks. No classes will be scheduled here.',
    )

    class Meta:
        ordering = ['day', 'start_time']

    def __str__(self):
        return f'{self.get_day_display()} {self.start_time:%H:%M}-{self.end_time:%H:%M}'

    def clean(self):
        # Missing or invalid values are already reported on their own fields.
        if self.day is None or self.start_time is None or self.end_time is None:
            return
        if self.end_time <= self.start_time:
            raise ValidationError({'end_time': 'End time must be after the start time.'})
        overlapping = TimeSlot.objects.filter(
            day=self.day,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
        ).exclude(pk=self.pk)
        if overlapping.exists():
            raise ValidationError(f'This overlaps with {overlapping.first()}.')


class TeachingAssignment(models.Model):
    """Which teacher teaches a course to a group. This is a fixed input to the solver."""

    # PROTECT stops a record being deleted while an assignment still uses it.
    course = models.ForeignKey(Course, on_delete=models.PROTECT)
    student_group = models.ForeignKey(StudentGroup, on_delete=models.PROTECT)
    teacher = models.ForeignKey(Teacher, on_delete=models.PROTECT)
    classes_per_week = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1)],
    )

    class Meta:
        ordering = ['course', 'student_group']
        constraints = [
            models.UniqueConstraint(
                fields=['course', 'student_group'],
                name='unique_course_per_group',
                violation_error_message='This group already has a teacher for this course.',
            ),
        ]

    def __str__(self):
        return f'{self.course.code} for {self.student_group} ({self.teacher})'
