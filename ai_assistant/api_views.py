from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from cases.serializers import LegalCaseSerializer
from cases.services import get_accessible_cases
from documents.models import CaseDocument
from .services import (
    AIConfigurationError,
    AIProviderError,
    ai_search_cases,
    extract_document_key_info,
    get_ai_status,
    summarize_case,
    summarize_document,
)


class AIStatusAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(get_ai_status())


class AISummarizeDocumentAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        doc_id = request.data.get('document_id')
        if not doc_id:
            return Response({'detail': 'document_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
        doc = get_object_or_404(
            CaseDocument,
            pk=doc_id,
            case__in=get_accessible_cases(request.user),
        )
        try:
            summary = summarize_document(doc, request.user)
            return Response({'document_id': doc.id, 'ai_summary': summary})
        except AIConfigurationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIProviderError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)


class AIExtractDocumentInfoAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        doc_id = request.data.get('document_id')
        if not doc_id:
            return Response({'detail': 'document_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
        doc = get_object_or_404(
            CaseDocument,
            pk=doc_id,
            case__in=get_accessible_cases(request.user),
        )
        try:
            info = extract_document_key_info(doc, request.user)
            return Response({'document_id': doc.id, 'ai_key_info': info})
        except AIConfigurationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIProviderError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)


class AISummarizeCaseAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        case_id = request.data.get('case_id')
        if not case_id:
            return Response({'detail': 'case_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
        legal_case = get_object_or_404(get_accessible_cases(request.user), pk=case_id)
        try:
            summary = summarize_case(legal_case, request.user)
            return Response({'case_id': legal_case.case_id, 'ai_summary': summary})
        except AIConfigurationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIProviderError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)


class AICaseSearchAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        query = (request.data.get('query') or '').strip()
        if not query:
            return Response({'detail': 'query is required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            result = ai_search_cases(query, get_accessible_cases(request.user), request.user)
            return Response(
                {
                    'query': query,
                    'explanation': result['explanation'],
                    'matched_cases': LegalCaseSerializer(result['matched_cases'], many=True).data,
                }
            )
        except AIConfigurationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIProviderError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
