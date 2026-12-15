from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from rail import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", views.logout, name="logout"),
    path("trains/<int:pk>/book/", views.book, name="book"),
    path("bookings/", views.bookings, name="bookings"),
    path("bookings/<uuid:reference>/", views.detail, name="detail"),
    path("bookings/<uuid:reference>/amend/", views.amend, name="amend"),
    path("bookings/<uuid:reference>/cancel/", views.cancel, name="cancel"),
    path("admin/", admin.site.urls),
]
