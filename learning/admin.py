# admin.py
from django.contrib import admin
from .models import *
from .models import StudentProfile


admin.site.register(Course)
admin.site.register(Module)
admin.site.register(Video)
admin.site.register(Enrollment)
admin.site.register(Progress)
admin.site.register(Review)
admin.site.register(Payment)


admin.site.register(StudentProfile)