from django.shortcuts import render
from apps.messages_scraper.models import MessageIndex, ScraperProvider


def dashboard(request):
    providers = ScraperProvider.objects.filter(is_active=True)
    default_provider = providers.filter(name__icontains='Mensagem').first() or providers.first()
    total_messages = MessageIndex.objects.count()
    mapped_count = MessageIndex.objects.filter(mapeado=True).count()
    pending_count = total_messages - mapped_count
    synced_count = MessageIndex.objects.filter(processado=True).count()

    context = {
        'providers': providers,
        'default_provider_id': default_provider.id if default_provider else '',
        'total_messages': total_messages,
        'mapped_count': mapped_count,
        'pending_count': pending_count,
        'synced_count': synced_count,
        'mapped_pct': round((mapped_count / total_messages * 100) if total_messages else 0),
    }
    return render(request, 'messages_scraper/dashboard.html', context)


def messages_list(request):
    providers = ScraperProvider.objects.filter(is_active=True)
    provider_id = request.GET.get('provider')
    search = request.GET.get('q', '').strip()

    messages = MessageIndex.objects.select_related('provider').all()
    if provider_id:
        messages = messages.filter(provider_id=provider_id)
    if search:
        messages = messages.filter(titulo__icontains=search)
    messages = messages.order_by('-created_at')[:200]

    context = {
        'providers': providers,
        'messages': messages,
        'selected_provider': provider_id,
        'search': search,
    }
    return render(request, 'messages_scraper/messages_list.html', context)


def providers_list(request):
    providers = ScraperProvider.objects.all()
    context = {'providers': providers}
    return render(request, 'messages_scraper/providers_list.html', context)
