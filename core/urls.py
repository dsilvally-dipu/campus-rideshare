"""
URL configuration for rideshare project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='core'),
    path('teamup/', views.teamup_list, name='teamup'),
    path('join/', views.teamup_join, name='teamupjoin'),
    path('leave/', views.teamup_leave, name='teamupleave'),
    path('create/', views.teamup_create, name='teamup_create'),
    path("search-location/", views.search_location, name="search_location"),
    path('register/', views.register, name="register"),
    path('login/', views.login, name="login"),
    path('logout/', views.logout, name="logout"),
    path("delete_teamup/", views.delete_teamup, name="delete_teamup"),
    path("details/", views.details, name="details"),
    path('teamupchat/<int:chatroom_id>/', views.teamup_chat, name="teamup_chat"),
    path("role/", views.role_selection, name="role_selection"),
    
]
