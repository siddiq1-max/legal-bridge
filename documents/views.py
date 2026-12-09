import os

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from cases.models import CaseActivity
from cases.services import can_edit_case, get_accessible_cases
from .extractors import extract_text_from_document
from .forms import CaseDocumentUploadForm
from .models import CaseDocument


def _get_accessible_documents(user):
    accessible_cases = get_accessible_cases(user)
    return CaseDocument.objects.select_related('case', 'uploaded_by').filter(case__in=accessible_cases)


@login_required
def document_list(request):
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    case_pk = request.GET.get('case', '').strip()

    documents = _get_accessible_documents(request.user)
    if query:
        documents = documents.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(case__case_id__icontains=query)
            | Q(case__title__icontains=query)
        )
    if category:
        documents = documents.filter(category=category)
    if case_pk and case_pk.isdigit():
        documents = documents.filter(case_id=int(case_pk))

    return render(
        request,
        'documents/document_list.html',
        {
            'documents': documents,
            'query': query,
            'selected_category': category,
            'selected_case': case_pk,
            'category_choices': CaseDocument.Category.choices,
            'cases': get_accessible_cases(request.user),
        },
    )


@login_required
def document_upload(request):
    initial = {}
    case_id = request.GET.get('case')
    if case_id and case_id.isdigit():
        initial['case'] = int(case_id)

    form = CaseDocumentUploadForm(
        request.POST or None,
        request.FILES or None,
        user=request.user,
        initial=initial,
    )
    if request.method == 'POST' and form.is_valid():
        doc = form.save(commit=False)
        doc.uploaded_by = request.user
        doc.save()
        extracted = extract_text_from_document(doc.file)
        if extracted:
            doc.extracted_text = extracted
            doc.save(update_fields=['extracted_text'])

        CaseActivity.objects.create(
            case=doc.case,
            user=request.user,
            action_type=CaseActivity.ActionType.DOCUMENT_UPLOADED,
            description=f'Document "{doc.title}" ({doc.get_category_display()}) uploaded.',
        )
        messages.success(request, f'Document "{doc.title}" uploaded and attached to {doc.case.case_id}.')
        return redirect('documents:document_detail', pk=doc.pk)

    return render(request, 'documents/document_form.html', {'form': form})


@login_required
def document_detail(request, pk):
    doc = get_object_or_404(_get_accessible_documents(request.user), pk=pk)
    if not doc.extracted_text and doc.file:
        extracted = extract_text_from_document(doc.file)
        if extracted:
            doc.extracted_text = extracted
            doc.save(update_fields=['extracted_text'])

    can_delete = (
        request.user.is_admin_role
        or doc.uploaded_by_id == request.user.id
        or can_edit_case(request.user, doc.case)
    )
    return render(
        request,
        'documents/document_detail.html',
        {
            'document': doc,
            'can_delete': can_delete,
            'is_image': doc.file_extension in ('.png', '.jpg', '.jpeg'),
            'is_pdf': doc.file_extension == '.pdf',
        },
    )


@login_required
def document_download(request, pk):
    doc = get_object_or_404(_get_accessible_documents(request.user), pk=pk)
    if not doc.file or not os.path.exists(doc.file.path):
        raise Http404('Document file not found on server.')
    return FileResponse(
        open(doc.file.path, 'rb'),
        as_attachment=True,
        filename=doc.filename,
    )


@login_required
def document_delete(request, pk):
    doc = get_object_or_404(_get_accessible_documents(request.user), pk=pk)
    can_delete = (
        request.user.is_admin_role
        or doc.uploaded_by_id == request.user.id
        or can_edit_case(request.user, doc.case)
    )
    if not can_delete:
        messages.error(request, 'You do not have permission to delete this document.')
        return redirect('documents:document_detail', pk=doc.pk)

    if request.method == 'POST':
        title = doc.title
        case_pk = doc.case_id
        if doc.file:
            doc.file.delete(save=False)
        doc.delete()
        messages.success(request, f'Document "{title}" deleted.')
        return redirect('cases:case_detail', pk=case_pk)

    return render(request, 'documents/document_confirm_delete.html', {'document': doc})
