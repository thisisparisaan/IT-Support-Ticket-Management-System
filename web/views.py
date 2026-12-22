from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.deletion import ProtectedError
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import User
from support.models import TicketComment
from tickets.models import Category, Ticket

from .forms import (
    AssignmentForm,
    CommentForm,
    RegistrationForm,
    TicketCreateForm,
    TicketStatusForm,
)


def login_view(request):
    if request.user.is_authenticated:
        return redirect('web:dashboard')

    error = None
    selected_account_type = ''
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        account_type = request.POST.get('account_type')
        selected_account_type = account_type
        user = authenticate(request, username=username, password=password)
        if user is not None:
            valid_account_types = (User.Role.CUSTOMER, User.Role.EXPERT)
            is_admin_expert_login = (
                user.role == User.Role.ADMIN
                and account_type == User.Role.EXPERT
            )
            if account_type not in valid_account_types or (
                user.role != account_type and not is_admin_expert_login
            ):
                error = 'The selected account type does not match your account.'
            else:
                login(request, user)
                return redirect('web:dashboard')
        else:
            error = 'The username or password was not recognized.'

    return render(request, 'web/login.html', {
        'error': error,
        'selected_account_type': selected_account_type,
    })


def register_view(request):
    if request.user.is_authenticated:
        return redirect('web:dashboard')

    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Your account has been created.')
        return redirect('web:dashboard')

    return render(request, 'web/register.html', {'form': form})


@require_POST
def logout_view(request):
    logout(request)
    return redirect('web:login')


def accessible_tickets_for(user):
    if user.role == User.Role.ADMIN:
        return Ticket.objects.all()
    if user.role == User.Role.EXPERT:
        return Ticket.objects.filter(assigned_to=user)
    if user.role == User.Role.CUSTOMER:
        return Ticket.objects.filter(customer=user)
    return Ticket.objects.none()


@login_required
def dashboard_view(request):
    tickets = accessible_tickets_for(request.user).select_related(
        'customer',
        'assigned_to',
        'category',
    )
    return render(request, 'web/dashboard.html', {
        'tickets': tickets,
        'ticket_count': tickets.count(),
        'open_count': tickets.exclude(
            status__in=[Ticket.Status.RESOLVED, Ticket.Status.CLOSED],
        ).count(),
    })


@login_required
def category_management_view(request):
    if request.user.role != User.Role.ADMIN:
        return HttpResponseForbidden('Only admins can manage categories.')

    categories = Category.objects.annotate(
        ticket_count=Count('tickets'),
    ).order_by('name')
    return render(request, 'web/category_management.html', {
        'categories': categories,
    })


@login_required
@require_POST
def delete_category_view(request, category_id):
    if request.user.role != User.Role.ADMIN:
        return HttpResponseForbidden('Only admins can delete categories.')

    category = get_object_or_404(Category, pk=category_id)
    if category.tickets.exists():
        messages.error(
            request,
            'This category is used by existing tickets. Deactivate it instead to keep ticket history.',
        )
    else:
        try:
            category.delete()
        except ProtectedError:
            messages.error(
                request,
                'This category is used by existing tickets. Deactivate it instead to keep ticket history.',
            )
        else:
            messages.success(request, 'Category deleted.')
    return redirect('web:category-management')


@login_required
@require_POST
def set_category_active_view(request, category_id):
    if request.user.role != User.Role.ADMIN:
        return HttpResponseForbidden('Only admins can manage categories.')

    category = get_object_or_404(Category, pk=category_id)
    requested_state = request.POST.get('is_active')
    if requested_state not in ('true', 'false'):
        messages.error(request, 'Choose a valid category status.')
    else:
        category.is_active = requested_state == 'true'
        category.save(update_fields=['is_active'])
        messages.success(
            request,
            'Category activated.' if category.is_active else 'Category deactivated.',
        )
    return redirect('web:category-management')


@login_required
def create_ticket_view(request):
    if request.user.role != User.Role.CUSTOMER:
        return HttpResponseForbidden('Only customers can create tickets.')

    form = TicketCreateForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        ticket = form.save(commit=False)
        ticket.customer = request.user
        ticket.save()
        messages.success(request, 'Your ticket has been created.')
        return redirect('web:ticket-detail', ticket_id=ticket.id)

    return render(request, 'web/ticket_form.html', {'form': form})


@login_required
def ticket_detail_view(request, ticket_id):
    ticket = get_object_or_404(
        accessible_tickets_for(request.user).select_related(
            'customer',
            'assigned_to',
            'category',
        ),
        pk=ticket_id,
    )
    comment_form = CommentForm(request.POST or None)
    if request.method == 'POST' and comment_form.is_valid():
        comment = comment_form.save(commit=False)
        comment.ticket = ticket
        comment.author = request.user
        comment.save()
        messages.success(request, 'Your reply has been added.')
        return redirect('web:ticket-detail', ticket_id=ticket.id)
    if request.method != 'POST':
        comment_form = CommentForm()

    context = {
        'ticket': ticket,
        'comments': TicketComment.objects.filter(ticket=ticket).select_related('author'),
        'comment_form': comment_form,
    }
    if request.user.role in (User.Role.EXPERT, User.Role.ADMIN):
        context['status_form'] = TicketStatusForm(initial={'status': ticket.status})
    if request.user.role == User.Role.ADMIN:
        context['assignment_form'] = AssignmentForm(
            initial={'assigned_to': ticket.assigned_to_id},
        )
    return render(request, 'web/ticket_detail.html', context)


@login_required
@require_POST
def update_ticket_status_view(request, ticket_id):
    if request.user.role not in (User.Role.EXPERT, User.Role.ADMIN):
        return HttpResponseForbidden('You cannot update ticket status.')

    ticket = get_object_or_404(accessible_tickets_for(request.user), pk=ticket_id)
    form = TicketStatusForm(request.POST)
    if form.is_valid():
        ticket.status = form.cleaned_data['status']
        ticket.save()
        messages.success(request, 'Ticket status updated.')
    else:
        messages.error(request, 'Choose a valid ticket status.')
    return redirect('web:ticket-detail', ticket_id=ticket.id)


@login_required
@require_POST
def assign_ticket_view(request, ticket_id):
    if request.user.role != User.Role.ADMIN:
        return HttpResponseForbidden('Only admins can assign tickets.')

    ticket = get_object_or_404(Ticket, pk=ticket_id)
    form = AssignmentForm(request.POST)
    if form.is_valid():
        ticket.assigned_to = form.cleaned_data['assigned_to']
        ticket.save(update_fields=['assigned_to'])
        messages.success(request, 'Ticket assignment updated.')
    else:
        messages.error(request, 'Choose a valid expert.')
    return redirect('web:ticket-detail', ticket_id=ticket.id)

# Create your views here.
