from django.urls import path

from . import views


app_name = 'web'

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('categories/', views.category_management_view, name='category-management'),
    path(
        'categories/<int:category_id>/delete/',
        views.delete_category_view,
        name='category-delete',
    ),
    path(
        'categories/<int:category_id>/status/',
        views.set_category_active_view,
        name='category-status',
    ),
    path('tickets/new/', views.create_ticket_view, name='ticket-create'),
    path('tickets/<uuid:ticket_id>/', views.ticket_detail_view, name='ticket-detail'),
    path(
        'tickets/<uuid:ticket_id>/status/',
        views.update_ticket_status_view,
        name='ticket-status',
    ),
    path(
        'tickets/<uuid:ticket_id>/assign/',
        views.assign_ticket_view,
        name='ticket-assign',
    ),
]
