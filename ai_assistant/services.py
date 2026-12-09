import json
import re

import requests
from django.conf import settings

from cases.models import CaseActivity
from documents.extractors import extract_text_from_document
from .models import AIInteractionLog


class AIConfigurationError(Exception):
    """Raised when no valid AI API key or provider configuration is present."""


class AIProviderError(Exception):
    """Raised when the configured AI provider fails or returns an unexpected response."""


class BaseAIProvider:
    def __init__(self, api_key: str, model: str, timeout: int = 45, base_url: str = ''):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.base_url = base_url

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        raise NotImplementedError


class GeminiProvider(BaseAIProvider):
    """Google Gemini REST API integration."""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        model = self.model or 'gemini-2.5-flash'
        url = (
            f'https://generativelanguage.googleapis.com/v1beta/models/'
            f'{model}:generateContent?key={self.api_key}'
        )
        payload = {
            'systemInstruction': {'parts': [{'text': system_prompt}]},
            'contents': [{'parts': [{'text': user_prompt}]}],
            'generationConfig': {'temperature': 0.2},
        }
        try:
            resp = requests.post(url, json=payload, timeout=self.timeout)
        except requests.RequestException as exc:
            raise AIProviderError(f'Failed to reach Gemini API: {exc}') from exc

        if resp.status_code >= 400:
            detail = _extract_error_message(resp)
            raise AIProviderError(f'Gemini API error ({resp.status_code}): {detail}')

        data = resp.json()
        try:
            parts = data['candidates'][0]['content']['parts']
            return '\n'.join(p.get('text', '') for p in parts).strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise AIProviderError('Unexpected response format from Gemini API.') from exc


class OpenAICompatibleProvider(BaseAIProvider):
    """OpenAI or OpenAI-compatible Chat Completions API integration."""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        base = (self.base_url or 'https://api.openai.com/v1').rstrip('/')
        url = f'{base}/chat/completions'
        model = self.model or 'gpt-4o-mini'
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json',
        }
        payload = {
            'model': model,
            'temperature': 0.2,
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt},
            ],
        }
        try:
            resp = requests.post(url, json=payload, headers=headers, timeout=self.timeout)
        except requests.RequestException as exc:
            raise AIProviderError(f'Failed to reach AI API endpoint: {exc}') from exc

        if resp.status_code >= 400:
            detail = _extract_error_message(resp)
            raise AIProviderError(f'AI API error ({resp.status_code}): {detail}')

        data = resp.json()
        try:
            return data['choices'][0]['message']['content'].strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise AIProviderError('Unexpected response format from OpenAI-compatible API.') from exc


class AnthropicProvider(BaseAIProvider):
    """Anthropic Claude integration via the official `anthropic` Python SDK."""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        import anthropic

        client = anthropic.Anthropic(api_key=self.api_key, timeout=self.timeout, max_retries=2)
        try:
            # Server-side fallbacks: if the model declines a request, the API
            # retries it on a suitable fallback model instead of failing outright.
            response = client.beta.messages.create(
                model=self.model or DEFAULT_MODELS['anthropic'],
                max_tokens=16000,
                system=system_prompt,
                messages=[{'role': 'user', 'content': user_prompt}],
                betas=['server-side-fallback-2026-07-01'],
                fallbacks='default',
            )
        except anthropic.AuthenticationError as exc:
            raise AIProviderError('Claude API rejected the API key. Check AI_API_KEY in .env.') from exc
        except anthropic.NotFoundError as exc:
            raise AIProviderError(f'Claude model "{self.model}" was not found. Check AI_MODEL in .env.') from exc
        except anthropic.RateLimitError as exc:
            raise AIProviderError('Claude API rate limit reached. Please try again shortly.') from exc
        except anthropic.APIStatusError as exc:
            raise AIProviderError(f'Claude API error ({exc.status_code}): {exc.message}') from exc
        except anthropic.APIConnectionError as exc:
            raise AIProviderError(f'Failed to reach the Claude API: {exc}') from exc

        if response.stop_reason == 'refusal':
            raise AIProviderError('Claude declined to process this request.')

        text = '\n'.join(block.text for block in response.content if block.type == 'text').strip()
        if not text:
            raise AIProviderError('Claude returned an empty response.')
        return text


DEFAULT_MODELS = {
    'anthropic': 'claude-opus-5-5',
    'gemini': 'gemini-2.5-flash',
    'openai': 'gpt-4o-mini',
    'openai_compatible': 'gpt-4o-mini',
}


def _extract_error_message(response) -> str:
    try:
        err = response.json()
        if isinstance(err, dict):
            if 'error' in err and isinstance(err['error'], dict):
                return err['error'].get('message') or str(err['error'])
            return err.get('detail') or str(err)
    except Exception:
        pass
    return response.text[:300]


def get_ai_status() -> dict:
    api_key = getattr(settings, 'AI_API_KEY', '').strip()
    provider = getattr(settings, 'AI_PROVIDER', 'gemini').strip().lower()
    model = getattr(settings, 'AI_MODEL', '').strip()
    configured = bool(api_key and not api_key.lower().startswith('your_'))
    return {
        'configured': configured,
        'provider': provider,
        'model': model or DEFAULT_MODELS.get(provider, ''),
    }


def get_ai_provider() -> BaseAIProvider:
    status = get_ai_status()
    if not status['configured']:
        raise AIConfigurationError(
            'AI API key is not configured. Open your .env file, set AI_PROVIDER '
            '(anthropic, gemini, openai, or openai_compatible) and AI_API_KEY, then restart the Django server.'
        )

    api_key = settings.AI_API_KEY.strip()
    timeout = getattr(settings, 'AI_TIMEOUT_SECONDS', 45)
    base_url = getattr(settings, 'AI_BASE_URL', '').strip()
    provider = status['provider']

    if provider in ('anthropic', 'claude'):
        return AnthropicProvider(api_key=api_key, model=status['model'], timeout=timeout)
    if provider == 'gemini':
        return GeminiProvider(api_key=api_key, model=status['model'], timeout=timeout)
    if provider in ('openai', 'openai_compatible'):
        return OpenAICompatibleProvider(
            api_key=api_key,
            model=status['model'],
            timeout=timeout,
            base_url=base_url,
        )
    raise AIConfigurationError(
        f'Unsupported AI_PROVIDER "{provider}". Use anthropic, gemini, openai, or openai_compatible.'
    )


def _get_document_text(document) -> str:
    if not document.extracted_text and document.file:
        extracted = extract_text_from_document(document.file)
        if extracted:
            document.extracted_text = extracted
            document.save(update_fields=['extracted_text'])
    return (document.extracted_text or '').strip()


def summarize_document(document, user) -> str:
    provider = get_ai_provider()
    text = _get_document_text(document)
    if not text:
        raise AIProviderError(
            'No readable text could be extracted from this document. '
            'Upload a text-based PDF, DOCX, TXT, MD, or CSV document.'
        )

    system_prompt = (
        'You are a legal assistant helping law firm staff review case files. '
        'Provide an accurate, concise, structured summary based strictly on the provided document text.'
    )
    user_prompt = (
        f'Document Title: {document.title}\n'
        f'Category: {document.get_category_display()}\n'
        f'Case: {document.case.case_id} - {document.case.title}\n\n'
        f'Document Content:\n{text[:18000]}\n\n'
        'Summarize the purpose of this document, main legal points, obligations, and key takeaways.'
    )
    summary = provider.generate(system_prompt, user_prompt)
    document.ai_summary = summary
    document.save(update_fields=['ai_summary', 'updated_at'])

    AIInteractionLog.objects.create(
        user=user,
        task_type=AIInteractionLog.TaskType.DOCUMENT_SUMMARY,
        case=document.case,
        document=document,
        query_text=f'Summarize document: {document.title}',
        response_text=summary,
        provider=settings.AI_PROVIDER,
        model_name=provider.model,
    )
    return summary


def extract_document_key_info(document, user) -> dict:
    provider = get_ai_provider()
    text = _get_document_text(document)
    if not text:
        raise AIProviderError(
            'No readable text could be extracted from this document. '
            'Upload a text-based PDF, DOCX, TXT, MD, or CSV document.'
        )

    system_prompt = (
        'You are a legal information extraction assistant. '
        'Extract factual information from the document and respond ONLY with valid JSON.'
    )
    user_prompt = (
        'Return a JSON object with keys: '
        '"parties" (list of strings), '
        '"key_dates" (list of strings), '
        '"monetary_amounts" (list of strings), '
        '"obligations_and_clauses" (list of strings), '
        '"risks_and_action_items" (list of strings).\n\n'
        f'Document Title: {document.title}\n'
        f'Document Content:\n{text[:18000]}'
    )
    raw = provider.generate(system_prompt, user_prompt)
    parsed = _parse_json_object(raw)

    document.ai_key_info = parsed
    document.save(update_fields=['ai_key_info', 'updated_at'])

    AIInteractionLog.objects.create(
        user=user,
        task_type=AIInteractionLog.TaskType.DOCUMENT_EXTRACT,
        case=document.case,
        document=document,
        query_text=f'Extract key info: {document.title}',
        response_text=json.dumps(parsed, indent=2),
        provider=settings.AI_PROVIDER,
        model_name=provider.model,
    )
    return parsed


def summarize_case(legal_case, user) -> str:
    provider = get_ai_provider()
    activities = legal_case.activities.all()[:10]
    documents = legal_case.documents.all()[:10]

    activity_lines = '\n'.join(
        f'- [{a.created_at:%Y-%m-%d}] {a.get_action_type_display()}: {a.description}'
        for a in activities
    ) or 'No activity logs recorded yet.'

    doc_lines = '\n'.join(
        f'- {d.title} ({d.get_category_display()})'
        + (f': {d.ai_summary[:300]}' if d.ai_summary else '')
        for d in documents
    ) or 'No attached documents.'

    system_prompt = (
        'You are a legal case management AI assistant. Produce an executive case brief '
        'covering case posture, key parties, current status, timeline highlights, and recommended next steps.'
    )
    user_prompt = (
        f'Case ID: {legal_case.case_id}\n'
        f'Title: {legal_case.title}\n'
        f'Category: {legal_case.category}\n'
        f'Status: {legal_case.get_status_display()}\n'
        f'Priority: {legal_case.get_priority_display()}\n'
        f'Client: {legal_case.client.full_name}\n'
        f'Assigned Lawyer: {legal_case.assigned_lawyer.full_name if legal_case.assigned_lawyer else "Unassigned"}\n'
        f'Court: {legal_case.court_name or "Not specified"}\n'
        f'Opposing Party: {legal_case.opposing_party or "Not specified"}\n'
        f'Filing Date: {legal_case.filing_date}\n'
        f'Hearing Date: {legal_case.hearing_date or "Not scheduled"}\n\n'
        f'Description:\n{legal_case.description}\n\n'
        f'Recent Activities:\n{activity_lines}\n\n'
        f'Attached Documents:\n{doc_lines}'
    )
    summary = provider.generate(system_prompt, user_prompt)
    legal_case.ai_summary = summary
    legal_case.save(update_fields=['ai_summary', 'updated_at'])

    CaseActivity.objects.create(
        case=legal_case,
        user=user,
        action_type=CaseActivity.ActionType.AI_ANALYZED,
        description='Generated AI case summary.',
    )
    AIInteractionLog.objects.create(
        user=user,
        task_type=AIInteractionLog.TaskType.CASE_SUMMARY,
        case=legal_case,
        query_text=f'Summarize case: {legal_case.case_id}',
        response_text=summary,
        provider=settings.AI_PROVIDER,
        model_name=provider.model,
    )
    return summary


def ai_search_cases(query: str, accessible_cases_qs, user) -> dict:
    provider = get_ai_provider()
    cases = list(accessible_cases_qs[:40])
    if not cases:
        return {
            'explanation': 'You currently have no accessible cases to search.',
            'matched_cases': [],
        }

    catalog = [
        {
            'case_id': c.case_id,
            'title': c.title,
            'category': c.category,
            'status': c.get_status_display(),
            'priority': c.get_priority_display(),
            'client': c.client.full_name,
            'lawyer': c.assigned_lawyer.full_name if c.assigned_lawyer else 'Unassigned',
            'court': c.court_name,
            'hearing_date': str(c.hearing_date) if c.hearing_date else '',
            'description': c.description[:250],
        }
        for c in cases
    ]

    system_prompt = (
        'You are an AI legal case search assistant. Given a user query and a JSON list of cases, '
        'return ONLY valid JSON with keys: "matched_case_ids" (list of matching case_id strings ranked by relevance) '
        'and "explanation" (concise explanation of why those cases match).'
    )
    user_prompt = f'User Search Query: {query}\n\nAvailable Cases:\n{json.dumps(catalog, indent=2)}'

    raw = provider.generate(system_prompt, user_prompt)
    parsed = _parse_json_object(raw)
    matched_ids = parsed.get('matched_case_ids') or []
    explanation = parsed.get('explanation') or raw

    case_map = {c.case_id: c for c in cases}
    matched_cases = [case_map[cid] for cid in matched_ids if cid in case_map]

    AIInteractionLog.objects.create(
        user=user,
        task_type=AIInteractionLog.TaskType.CASE_SEARCH,
        query_text=query,
        response_text=explanation,
        provider=settings.AI_PROVIDER,
        model_name=provider.model,
    )
    return {
        'explanation': explanation,
        'matched_cases': matched_cases,
    }


def _parse_json_object(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    fence_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    try:
        data = json.loads(cleaned)
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        pass
    return {'raw_response': raw_text}
