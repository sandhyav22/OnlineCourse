from django.urls import path
from . import views

urlpatterns = [

 
    # Authentication
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Courses
    path('', views.home, name='home'),
    path('courses/', views.course_list, name='course_list'),
    path('course/<int:course_id>/', views.course_detail, name='course_detail'),
    path('course/<int:course_id>/buy/', views.buy_course, name='buy_course'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    path('buy/<int:course_id>/', views.buy_course, name='buy_course'),
    path('payments/', views.payment_history, name='payment_history'),

    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),


    # Video & Progress
    path('video/<int:video_id>/', views.watch_video, name='watch_video'),

    # Reviews
    path('course/<int:course_id>/review/', views.add_review, name='add_review'),

    # Payment
    path('payment/success/', views.payment_success, name='payment_success'),
    path('payment/failed/', views.payment_failed, name='payment_failed'),


    path('profile/', views.student_profile, name='student_profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    
    path('courses/', views.course_list, name='courses'),  # <-- notice the name
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('invoice/<int:payment_id>/',views.download_invoice,name='download_invoice'),
    path( "certificate/<int:course_id>/",views.download_certificate,name="download_certificate"),
]
