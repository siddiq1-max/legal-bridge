from rest_framework import permissions, viewsets
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser

from cases.models import CaseActivity
from cases.services import get_accessible_cases
from .extractors import extract_text_from_document
from .models import CaseDocument
from .serializers import CaseDocumentSerializer


class CaseDocumentViewSet(viewsets.ModelViewSet):
    serializer_class = CaseDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ['case', 'category', 'file_extension']
    search_fields = ['title', 'description', 'case__case_id']

    def get_queryset(self):
        return CaseDocument.objects.select_related('case', 'uploaded_by').filter(
            case__in=get_accessible_cases(self.request.user)
        )

    def perform_create(self, serializer):
        doc = serializer.save(uploaded_by=self.request.user)
        extracted = extract_text_from_document(doc.file)
        if extracted:
            doc.extracted_text = extracted
            doc.save(update_fields=['extracted_text'])
        CaseActivity.objects.create(
            case=doc.case,
            user=self.request.user,
            action_type=CaseActivity.ActionType.DOCUMENT_UPLOADED,
            description=f'Document "{doc.title}" uploaded via REST API.',
        )
