from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from cases.services import get_accessible_cases
from documents.models import CaseDocument
from .models import AIInteractionLog
from .services import (
    AIConfigurationError,
    AIProviderError,
    ai_search_cases,
    extract_document_key_info,
    get_ai_status,
    summarize_case,
    summarize_document,
)


@login_required
def ai_hub(request):
    accessible_cases = get_accessible_cases(request.user)
    accessible_docs = CaseDocument.objects.select_related('case').filter(case__in=accessible_cases)
    recent_logs = AIInteractionLog.objects.filter(user=request.user).select_related('case', 'document')[:10]

    search_query = ''
    search_result = None

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'case_search':
            search_query = (request.POST.get('query') or '').strip()
            if not search_query:
                messages.warning(request, 'Please enter a search question or keywords.')
            else:
                try:
                    search_result = ai_search_cases(search_query, accessible_cases, request.user)
                except (AIConfigurationError, AIProviderError) as exc:
                    messages.error(request, str(exc))

    return render(
        request,
        'ai_assistant/ai_hub.html',
        {
            'ai_status': get_ai_status(),
            'cases': accessible_cases[:25],
            'documents': accessible_docs[:25],
            'recent_logs': recent_logs,
            'search_query': search_query,
            'search_result': search_result,
        },
    )


@login_required
def summarize_case_view(request, pk):
    legal_case = get_object_or_404(get_accessible_cases(request.user), pk=pk)
    if request.method == 'POST':
        try:
            summarize_case(legal_case, request.user)
            messages.success(request, f'AI summary generated for case {legal_case.case_id}.')
        except (AIConfigurationError, AIProviderError) as exc:
            messages.error(request, str(exc))
    return redirect('cases:case_detail', pk=legal_case.pk)


@login_required
def summarize_document_view(request, pk):
    accessible_cases = get_accessible_cases(request.user)
    doc = get_object_or_404(CaseDocument, pk=pk, case__in=accessible_cases)
    if request.method == 'POST':
        try:
            summarize_document(doc, request.user)
            messages.success(request, f'AI summary generated for "{doc.title}".')
        except (AIConfigurationError, AIProviderError) as exc:
            messages.error(request, str(exc))
    return redirect('documents:document_detail', pk=doc.pk)


@login_required
def extract_document_info_view(request, pk):
    accessible_cases = get_accessible_cases(request.user)
    doc = get_object_or_404(CaseDocument, pk=pk, case__in=accessible_cases)
    if request.method == 'POST':
        try:
            extract_document_key_info(doc, request.user)
            messages.success(request, f'Key legal information extracted from "{doc.title}".')
        except (AIConfigurationError, AIProviderError) as exc:
            messages.error(request, str(exc))
    return redirect('documents:document_detail', pk=doc.pk)
