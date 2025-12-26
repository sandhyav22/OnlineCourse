import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.conf import settings
from django.http import JsonResponse
import razorpay
from .models import (
    Course,
    Module,
    Video,
    Enrollment,
    Progress,
    Review,
    Payment,
    StudentProfile   # ✅ ADD THIS
)

from .forms import ReviewForm
from .models import StudentProfile
from .forms import StudentProfileForm
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count
from .models import Payment
from django.db.models import Avg
from .models import Payment
from .utils import generate_invoice
from .utils import generate_certificate
from django.http import FileResponse, Http404



def home(request):
    return render(request, "learning/home.html")


def about(request):
    return render(request, 'learning/about.html')

def contact(request):
    return render(request, 'learning/contact.html')

def register_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
            return redirect("register")

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
        login(request, user)
        return redirect("course_list")

    return render(request, "learning/register.html")

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect("dashboard")
        else:
            messages.error(request, "Invalid credentials")

    return render(request, "learning/login.html")


def logout_view(request):
    logout(request)
    return redirect("login")

def course_list(request):
    courses = Course.objects.all().annotate(
        avg_rating=Avg('review__rating')
    )
    return render(request, 'learning/course_list.html', {
        'courses': courses
    })
    
@login_required
def course_detail(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    modules = Module.objects.filter(course=course)
    enrolled = Enrollment.objects.filter(
        student=request.user, course=course
    ).exists()

    reviews = Review.objects.filter(course=course)

    return render(request, "learning/course_detail.html", {
        "course": course,
        "modules": modules,
        "enrolled": enrolled,
        "reviews": reviews
    })

@login_required
def dashboard(request):
    enrollments = Enrollment.objects.filter(student=request.user)
    dashboard_data = []

    labels = []
    progress_values = []

    for enroll in enrollments:
        total_videos = Video.objects.filter(
            module__course=enroll.course
        ).count()

        watched = Progress.objects.filter(
            enrollment=enroll, watched=True
        ).count()

        progress = int((watched / total_videos) * 100) if total_videos else 0

        dashboard_data.append({
            "course": enroll.course,
            "progress": progress,
            "completed": enroll.completed
        })

        labels.append(enroll.course.title)
        progress_values.append(progress)

    recommendations = Course.objects.exclude(
        id__in=[e.course.id for e in enrollments]
    )

    return render(request, "learning/dashboard.html", {
        "dashboard_data": dashboard_data,
        "recommendations": recommendations,
        "labels": labels,
        "progress_values": progress_values
    })


@login_required
def watch_video(request, video_id):
    video = get_object_or_404(Video, id=video_id)
    enrollment = get_object_or_404(
        Enrollment,
        student=request.user,
        course=video.module.course
    )

    progress, created = Progress.objects.get_or_create(
        enrollment=enrollment,
        video=video
    )
    progress.watched = True
    progress.save()

    # Check course completion
    total_videos = Video.objects.filter(
        module__course=enrollment.course
    ).count()

    watched = Progress.objects.filter(
        enrollment=enrollment, watched=True
    ).count()

    if watched == total_videos and total_videos > 0:
        enrollment.completed = True
        enrollment.save()

    return render(request, "learning/watch_video.html", {"video": video})


@login_required
def add_review(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    enrollment = Enrollment.objects.filter(
        student=request.user,
        course=course,
        completed=True
    ).first()

    if not enrollment:
        messages.error(request, "Complete course before reviewing")
        return redirect("course_detail", course_id=course.id)

    if request.method == "POST":
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.student = request.user
            review.course = course
            review.save()
            messages.success(request, "Review added successfully")
            return redirect("course_detail", course_id=course.id)
    else:
        form = ReviewForm()

    return render(request, "learning/add_review.html", {"form": form})

@login_required
def buy_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)

    # ✅ Prevent duplicate enrollment
    if Enrollment.objects.filter(student=request.user, course=course).exists():
        messages.info(request, "You are already enrolled in this course.")
        return redirect('dashboard')

    # ✅ Razorpay client
    client = razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )

    try:
        # ✅ Create Razorpay order (amount in paise)
        order = client.order.create({
            "amount": int(course.price * 100),
            "currency": "INR",
            "payment_capture": 1
        })

        # ✅ Save payment entry
        payment = Payment.objects.create(
            user=request.user,
            course=course,
            razorpay_order_id=order['id'],
            status="CREATED",
            amount=course.price
        )

    except Exception as e:
        messages.error(request, "Payment gateway error. Try again later.")
        return redirect('course_list')

    return render(request, 'learning/payment.html', {
        'course': course,
        'order': order,
        'payment': payment,
        'razorpay_key': settings.RAZORPAY_KEY_ID
    })


@login_required
def payment_success(request):
    if request.method == "POST":
        razorpay_payment_id = request.POST.get('razorpay_payment_id')
        razorpay_order_id = request.POST.get('razorpay_order_id')

        payment = Payment.objects.get(
            razorpay_order_id=razorpay_order_id
        )

        payment.razorpay_payment_id = razorpay_payment_id
        payment.status = "SUCCESS"
        payment.save()

        Enrollment.objects.create(
            student=request.user,
            course=payment.course
        )

        return redirect('dashboard')


@login_required
def payment_failed(request):
    messages.error(request, "Payment failed. Try again.")
    return redirect("course_list")



@login_required
def student_profile(request):
    profile = get_object_or_404(StudentProfile, user=request.user)
    enrollments = Enrollment.objects.filter(student=request.user)

    return render(request, "learning/profile.html", {
        "profile": profile,
        "enrollments": enrollments
    })


@login_required
def edit_profile(request):
    profile, created = StudentProfile.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST":
        form = StudentProfileForm(
            request.POST,
            request.FILES,
            instance=profile
        )
        if form.is_valid():
            request.user.email = request.POST.get("email")
            request.user.save()
            form.save()
            messages.success(request, "Profile updated successfully")
            return redirect("student_profile")
    else:
        form = StudentProfileForm(instance=profile)

    return render(request, "learning/edit_profile.html", {"form": form})





@login_required
def student_profile(request):
    profile, created = StudentProfile.objects.get_or_create(
        user=request.user
    )

    enrollments = Enrollment.objects.filter(student=request.user)

    return render(request, "learning/profile.html", {
        "profile": profile,
        "enrollments": enrollments,
        "completion": profile.completion_percentage()
    })




@staff_member_required
def admin_dashboard(request):

    total_students = User.objects.filter(is_staff=False).count()
    total_courses = Course.objects.count()

    course_data = (
        Enrollment.objects
        .values('course__title')
        .annotate(count=Count('id'))
    )

    labels = [c['course__title'] for c in course_data]
    data = [c['count'] for c in course_data]

    return render(request, 'learning/admin_dashboard.html', {
        'total_students': total_students,
        'total_courses': total_courses,
        'labels': labels,
        'data': data,
    })


@login_required
def payment_history(request):
    payments = Payment.objects.filter(user=request.user).order_by('-created_at')

    return render(request, 'learning/payment_history.html', {
        'payments': payments
    })

@staff_member_required
def all_payments(request):
    payments = Payment.objects.all().order_by('-created_at')
    return render(request, 'learning/all_payments.html', {'payments': payments})

@login_required
def download_invoice(request, payment_id):
    payment = get_object_or_404(
        Payment,
        id=payment_id,
        user=request.user
    )
    return generate_invoice(payment)


@login_required
def download_certificate(request, course_id):
    try:
        enrollment = Enrollment.objects.get(
            student=request.user,
            course_id=course_id,
            completed=True
        )
    except Enrollment.DoesNotExist:
        raise Http404("Certificate not available")

    filepath = generate_certificate(request.user, enrollment.course)

    return FileResponse(
        open(filepath, "rb"),
        as_attachment=True,
        filename=os.path.basename(filepath)
    )
def contact(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        subject = request.POST.get("subject")
        message = request.POST.get("message")

        # You can later send email / save to DB
        messages.success(
            request,
            "Thank you! Your message has been sent successfully."
        )

    return render(request, "learning/contact.html")