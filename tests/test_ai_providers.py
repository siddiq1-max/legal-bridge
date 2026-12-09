"""Unit tests for the AI provider layer (no network calls)."""
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase, override_settings

from ai_assistant.services import (
    AIProviderError,
    AnthropicProvider,
    get_ai_provider,
    get_ai_status,
)


def _fake_response(stop_reason='end_turn', blocks=None):
    if blocks is None:
        blocks = [SimpleNamespace(type='thinking', thinking=''), SimpleNamespace(type='text', text='Case brief.')]
    return SimpleNamespace(stop_reason=stop_reason, content=blocks)


class AnthropicProviderTests(SimpleTestCase):
    @override_settings(AI_PROVIDER='anthropic', AI_API_KEY='sk-ant-test', AI_MODEL='')
    def test_default_model_and_provider_selection(self):
        self.assertEqual(get_ai_status()['model'], 'claude-opus-5-5')
        self.assertIsInstance(get_ai_provider(), AnthropicProvider)

    @mock.patch('anthropic.Anthropic')
    def test_returns_text_blocks_only_and_sends_fallbacks(self, client_cls):
        create = client_cls.return_value.beta.messages.create
        create.return_value = _fake_response()
        out = AnthropicProvider('sk-ant-test', 'claude-opus-5-5').generate('sys', 'user')
        self.assertEqual(out, 'Case brief.')
        kwargs = create.call_args.kwargs
        self.assertEqual(kwargs['model'], 'claude-opus-5-5')
        self.assertEqual(kwargs['system'], 'sys')
        self.assertEqual(kwargs['fallbacks'], 'default')
        self.assertNotIn('temperature', kwargs)

    @mock.patch('anthropic.Anthropic')
    def test_refusal_raises_clear_error(self, client_cls):
        client_cls.return_value.beta.messages.create.return_value = _fake_response('refusal', [])
        with self.assertRaisesMessage(AIProviderError, 'declined'):
            AnthropicProvider('sk-ant-test', 'claude-opus-5-5').generate('sys', 'user')
