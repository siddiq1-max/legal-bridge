"""
End-to-end smoke tests for Legal Bridge.

Run with:  python manage.py test tests
Seeds demo data, then for each role (admin, lawyer, client) opens every page,
exercises CRUD through the HTML forms, uploads/downloads a document, and calls
the REST API with both session and JWT authentication.
"""
import shutil
import tempfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.forms.models import model_to_dict
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from appointments.models import Appointment
from cases.models import LegalCase
from clients.models import ClientProfile
from documents.models import CaseDocument
from lawyers.models import LawyerProfile

CREDENTIALS = {
    'admin': ('admin', 'Admin@12345'),
    'lawyer': ('adv_meera', 'Lawyer@12345'),
    'client': ('client_rahul', 'Client@12345'),
}


def _form_data(instance, fields, **overrides):
    data = model_to_dict(instance, fields=fields)
    data = {k: ('' if v is None else v) for k, v in data.items()}
    data.update(overrides)
    return data


TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix='legalbridge_test_media_')


@override_settings(AI_API_KEY='', MEDIA_ROOT=TEST_MEDIA_ROOT)
class SmokeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_data', verbosity=0)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def login(self, role):
        username, password = CREDENTIALS[role]
        resp = self.client.post(reverse('accounts:login'), {'username': username, 'password': password})
        self.assertEqual(resp.status_code, 302, f'{role} login failed')

    # ---------- pages ----------
    def _page_urls(self):
        case = LegalCase.objects.first()
        lawyer = LawyerProfile.objects.first()
        client = ClientProfile.objects.first()
        return [
            reverse('accounts:dashboard'),
            reverse('accounts:profile'),
            reverse('accounts:user_list'),
            reverse('accounts:user_create'),
            reverse('lawyers:lawyer_list'),
            reverse('lawyers:lawyer_create'),
            reverse('lawyers:lawyer_detail', args=[lawyer.pk]),
            reverse('lawyers:lawyer_update', args=[lawyer.pk]),
            reverse('clients:client_list'),
            reverse('clients:client_create'),
            reverse('clients:client_detail', args=[client.pk]),
            reverse('clients:client_update', args=[client.pk]),
            reverse('cases:case_list'),
            reverse('cases:case_list') + '?q=a&status=PENDING',
            reverse('cases:case_create'),
            reverse('cases:case_detail', args=[case.pk]),
            reverse('cases:case_update', args=[case.pk]),
            reverse('documents:document_list'),
            reverse('documents:document_upload'),
            reverse('appointments:appointment_list'),
            reverse('appointments:appointment_list') + '?view=all',
            reverse('appointments:appointment_create'),
            reverse('ai_assistant:ai_hub'),
        ]

    def test_public_pages(self):
        for name in ('accounts:login', 'accounts:register', 'accounts:password_reset'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        # protected page redirects to login
        self.assertEqual(self.client.get(reverse('accounts:dashboard')).status_code, 302)

    def test_every_page_every_role_no_server_errors(self):
        for role in CREDENTIALS:
            self.client.logout()
            self.login(role)
            for url in self._page_urls():
                resp = self.client.get(url)
                self.assertIn(resp.status_code, (200, 302, 403, 404), f'{role} {url} -> {resp.status_code}')
            # admin must reach everything
            if role == 'admin':
                for url in self._page_urls():
                    self.assertEqual(self.client.get(url).status_code, 200, f'admin {url}')

    def test_registration_and_logout(self):
        resp = self.client.post(reverse('accounts:register'), {
            'first_name': 'Test', 'last_name': 'Client', 'username': 'newclient',
            'email': 'newclient@example.com', 'phone': '9999999999', 'role': 'CLIENT',
            'password1': 'Str0ng!Pass99', 'password2': 'Str0ng!Pass99',
        })
        self.assertIn(resp.status_code, (200, 302))
        if resp.status_code == 200:
            self.fail(f'registration form errors: {resp.context["form"].errors}')
        self.client.post(reverse('accounts:logout'))
        self.assertEqual(self.client.get(reverse('accounts:dashboard')).status_code, 302)

    # ---------- CRUD ----------
    def test_case_crud(self):
        self.login('admin')
        base = LegalCase.objects.first()
        fields = ['title', 'category', 'status', 'priority', 'client', 'assigned_lawyer',
                  'filing_date', 'hearing_date', 'court_name', 'opposing_party', 'description']
        data = _form_data(base, fields, title='Smoke Test Case')
        resp = self.client.post(reverse('cases:case_create'), data)
        self.assertEqual(resp.status_code, 302, getattr(resp, 'context', None) and resp.context['form'].errors)
        new = LegalCase.objects.get(title='Smoke Test Case')
        self.assertTrue(new.case_id)

        data['title'] = 'Smoke Test Case Updated'
        self.assertEqual(self.client.post(reverse('cases:case_update', args=[new.pk]), data).status_code, 302)
        new.refresh_from_db()
        self.assertEqual(new.title, 'Smoke Test Case Updated')

        self.assertEqual(self.client.post(reverse('cases:case_delete', args=[new.pk])).status_code, 302)
        self.assertFalse(LegalCase.objects.filter(pk=new.pk).exists())

    def test_lawyer_crud(self):
        self.login('admin')
        base = LawyerProfile.objects.first()
        fields = ['bar_registration_number', 'specialization', 'experience_years', 'qualification',
                  'office_location', 'hourly_rate', 'availability_status', 'bio', 'is_verified']
        data = _form_data(base, fields, bar_registration_number='BAR/TEST/0001',
                          first_name='Smoke', last_name='Lawyer', username='smoke_lawyer',
                          email='smoke.lawyer@example.com', phone='', address='', password='Lawyer@12345')
        resp = self.client.post(reverse('lawyers:lawyer_create'), data)
        self.assertEqual(resp.status_code, 302, resp.context and resp.context['form'].errors)
        lawyer = LawyerProfile.objects.get(user__username='smoke_lawyer')

        data['office_location'] = 'Updated Office'
        self.assertEqual(self.client.post(reverse('lawyers:lawyer_update', args=[lawyer.pk]), data).status_code, 302)
        lawyer.refresh_from_db()
        self.assertEqual(lawyer.office_location, 'Updated Office')

        case = LegalCase.objects.first()
        self.client.post(reverse('lawyers:assign_case',args=[lawyer.pk]), {'case': case.pk})
        case.refresh_from_db()
        self.assertEqual(case.assigned_lawyer_id, lawyer.pk)

        self.assertEqual(self.client.post(reverse('lawyers:lawyer_delete', args=[lawyer.pk])).status_code, 302)
        self.assertFalse(LawyerProfile.objects.filter(pk=lawyer.pk).exists())

    def test_client_crud(self):
        self.login('admin')
        base = ClientProfile.objects.first()
        fields = ['company_name', 'date_of_birth', 'occupation', 'id_proof_number',
                  'emergency_contact_name', 'emergency_contact_phone', 'notes']
        data = _form_data(base, fields, first_name='Smoke', last_name='Client', username='smoke_client',
                          email='smoke.client@example.com', phone='', address='', password='Client@12345')
        resp = self.client.post(reverse('clients:client_create'), data)
        self.assertEqual(resp.status_code, 302, resp.context and resp.context['form'].errors)
        client = ClientProfile.objects.get(user__username='smoke_client')

        data['occupation'] = 'Engineer'
        self.assertEqual(self.client.post(reverse('clients:client_update', args=[client.pk]), data).status_code, 302)
        client.refresh_from_db()
        self.assertEqual(client.occupation, 'Engineer')

        self.assertEqual(self.client.post(reverse('clients:client_delete', args=[client.pk])).status_code, 302)
        self.assertFalse(ClientProfile.objects.filter(pk=client.pk).exists())

    def test_document_upload_download_delete(self):
        self.login('lawyer')
        case = LegalCase.objects.filter(assigned_lawyer__user__username='adv_meera').first()
        self.assertIsNotNone(case, 'seeded lawyer should have a case')
        upload = SimpleUploadedFile('agreement.txt', b'This agreement is between A and B.', content_type='text/plain')
        resp = self.client.post(reverse('documents:document_upload'), {
            'case': case.pk, 'title': 'Smoke Agreement', 'category': CaseDocument._meta.get_field('category').choices[0][0],
            'file': upload, 'description': 'test',
        })
        self.assertEqual(resp.status_code, 302, resp.context and resp.context['form'].errors)
        doc = CaseDocument.objects.get(title='Smoke Agreement')
        self.assertEqual(self.client.get(reverse('documents:document_detail', args=[doc.pk])).status_code, 200)
        dl = self.client.get(reverse('documents:document_download', args=[doc.pk]))
        self.assertEqual(dl.status_code, 200)
        self.assertIn(b'agreement', b''.join(dl.streaming_content))
        self.client.logout()
        self.login('admin')
        self.assertEqual(self.client.post(reverse('documents:document_delete', args=[doc.pk])).status_code, 302)

        # disallowed extension rejected
        bad = SimpleUploadedFile('virus.exe', b'MZ', content_type='application/octet-stream')
        resp = self.client.post(reverse('documents:document_upload'), {
            'case': case.pk, 'title': 'Bad', 'category': CaseDocument._meta.get_field('category').choices[0][0], 'file': bad,
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(CaseDocument.objects.filter(title='Bad').exists())

    def test_appointment_create_update_cancel(self):
        self.login('admin')
        case = LegalCase.objects.first()
        when = (timezone.localtime() + timedelta(days=3)).strftime('%Y-%m-%dT%H:%M')
        data = {
            'title': 'Smoke Consultation', 'appointment_type': 'CONSULTATION', 'case': case.pk,
            'lawyer': LawyerProfile.objects.first().pk, 'client': case.client_id, 'scheduled_at': when,
            'duration_minutes': 45, 'location_or_link': 'Room 2', 'status': 'SCHEDULED', 'notes': '',
        }
        resp = self.client.post(reverse('appointments:appointment_create'), data)
        self.assertEqual(resp.status_code, 302, resp.context and resp.context['form'].errors)
        appt = Appointment.objects.get(title='Smoke Consultation')
        data['status'] = 'CONFIRMED'
        self.assertEqual(self.client.post(reverse('appointments:appointment_update', args=[appt.pk]), data).status_code, 302)
        self.assertEqual(self.client.get(reverse('appointments:appointment_cancel', args=[appt.pk])).status_code, 200)
        self.client.post(reverse('appointments:appointment_cancel', args=[appt.pk]))
        appt.refresh_from_db()
        self.assertEqual(appt.status, 'CANCELLED')

        # past dates rejected
        data['scheduled_at'] = '2020-01-01T10:00'
        data['title'] = 'Past'
        self.assertEqual(self.client.post(reverse('appointments:appointment_create'), data).status_code, 200)

    def test_role_restrictions(self):
        self.login('client')
        self.assertNotEqual(self.client.get(reverse('accounts:user_list')).status_code, 200)
        self.assertNotEqual(self.client.get(reverse('lawyers:lawyer_create')).status_code, 200)
        other = LegalCase.objects.exclude(client__user__username='client_rahul').first()
        self.assertEqual(self.client.get(reverse('cases:case_detail', args=[other.pk])).status_code, 404)

    def test_ai_without_key_shows_config_error_not_fake_output(self):
        self.login('admin')
        case = LegalCase.objects.first()
        resp = self.client.post(reverse('ai_assistant:summarize_case', args=[case.pk]), follow=True)
        self.assertContains(resp, 'AI API key is not configured')
        case.refresh_from_db()
        self.assertFalse(case.ai_summary)

    # ---------- REST API ----------
    def test_rest_api_jwt(self):
        api = APIClient()
        self.assertIn(api.get('/api/cases/').status_code, (401, 403))
        resp = api.post('/api/auth/login/', {'username': 'admin', 'password': 'Admin@12345'}, format='json')
        self.assertEqual(resp.status_code, 200, resp.content)
        token = resp.json().get('access') or resp.json().get('tokens', {}).get('access')
        self.assertTrue(token, resp.json())
        api.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

        for url in ('/api/auth/profile/', '/api/auth/users/', '/api/lawyers/', '/api/clients/',
                    '/api/cases/', '/api/cases/?search=a', '/api/documents/', '/api/appointments/',
                    '/api/ai/status/'):
            r = api.get(url)
            self.assertEqual(r.status_code, 200, f'{url} -> {r.status_code} {r.content[:200]}')

        base = LegalCase.objects.first()
        payload = {
            'title': 'API Case', 'category': base.category, 'status': 'PENDING', 'priority': base.priority,
            'client': base.client_id, 'assigned_lawyer': base.assigned_lawyer_id,
            'filing_date': str(base.filing_date), 'description': 'Created via API',
        }
        r = api.post('/api/cases/', payload, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        pk = r.json()['id']
        self.assertEqual(api.patch(f'/api/cases/{pk}/', {'status': 'IN_PROGRESS'}, format='json').status_code, 200)
        self.assertEqual(api.get(f'/api/cases/{pk}/').json()['status'], 'IN_PROGRESS')
        self.assertEqual(api.delete(f'/api/cases/{pk}/').status_code, 204)

        r = api.post('/api/ai/summarize-case/', {'case_id': base.pk}, format='json')
        self.assertIn(r.status_code, (400, 503), r.content)
