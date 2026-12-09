from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from appointments.models import Appointment
from cases.models import CaseActivity, LegalCase
from documents.models import CaseDocument
from lawyers.models import LawyerProfile

User = get_user_model()


class Command(BaseCommand):
    help = 'Populate Legal Bridge with realistic sample users, lawyers, clients, cases, documents, and appointments.'

    def handle(self, *args, **options):
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@legalbridge.local',
                'first_name': 'Siddiq',
                'last_name': 'Admin',
                'role': User.Role.ADMIN,
                'is_staff': True,
                'is_superuser': True,
                'phone': '+91-9876500001',
                'address': 'Legal Bridge Chambers, MG Road, Kochi',
            },
        )
        if created:
            admin_user.set_password('Admin@12345')
            admin_user.save()

        lawyer_specs = [
            (
                'adv_meera',
                'meera.nair@legalbridge.local',
                'Meera',
                'Nair',
                'BAR/KL/2016/1042',
                LawyerProfile.Specialization.CORPORATE,
                9,
                'LL.M. Corporate & Commercial Law',
                'Suite 402, High Court Chambers, Ernakulam',
                '3500.00',
                LawyerProfile.Availability.AVAILABLE,
            ),
            (
                'adv_arjun',
                'arjun.menon@legalbridge.local',
                'Arjun',
                'Menon',
                'BAR/KL/2014/0819',
                LawyerProfile.Specialization.CIVIL,
                11,
                'LL.B. (Hons), Civil & Property Litigation',
                'Block B, District Bar Complex, Kollam',
                '2800.00',
                LawyerProfile.Availability.AVAILABLE,
            ),
            (
                'adv_sophia',
                'sophia.thomas@legalbridge.local',
                'Sophia',
                'Thomas',
                'BAR/KL/2019/2215',
                LawyerProfile.Specialization.IP,
                6,
                'LL.M. Intellectual Property & Tech Law',
                'TechPark Legal Wing, Technopark, Trivandrum',
                '3200.00',
                LawyerProfile.Availability.BUSY,
            ),
        ]

        lawyers = []
        for idx, (uname, email, fn, ln, bar, spec, exp, qual, loc, rate, avail) in enumerate(lawyer_specs, start=1):
            u, u_created = User.objects.get_or_create(
                username=uname,
                defaults={
                    'email': email,
                    'first_name': fn,
                    'last_name': ln,
                    'role': User.Role.LAWYER,
                    'phone': f'+91-987651000{idx}',
                },
            )
            if u_created:
                u.set_password('Lawyer@12345')
                u.save()
            lp = u.lawyer_profile
            lp.bar_registration_number = bar
            lp.specialization = spec
            lp.experience_years = exp
            lp.qualification = qual
            lp.office_location = loc
            lp.hourly_rate = rate
            lp.availability_status = avail
            lp.bio = f'Experienced practitioner specializing in {spec} with {exp} years of courtroom and advisory experience.'
            lp.save()
            lawyers.append(lp)

        client_specs = [
            ('client_rahul', 'rahul.verma@example.com', 'Rahul', 'Verma', 'Verma Logistics Pvt Ltd', 'Operations Director'),
            ('client_ananya', 'ananya.rao@example.com', 'Ananya', 'Rao', '', 'Software Architect'),
            ('client_apex', 'legal@apexbuilders.example.com', 'Vikram', 'Kurian', 'Apex Builders & Infra', 'Managing Partner'),
            ('client_daniel', 'daniel.joseph@example.com', 'Daniel', 'Joseph', 'Coastal Exports', 'Founder'),
        ]

        clients = []
        for idx, (uname, email, fn, ln, company, occ) in enumerate(client_specs, start=1):
            u, u_created = User.objects.get_or_create(
                username=uname,
                defaults={
                    'email': email,
                    'first_name': fn,
                    'last_name': ln,
                    'role': User.Role.CLIENT,
                    'phone': f'+91-987652000{idx}',
                    'address': 'Kerala, India',
                },
            )
            if u_created:
                u.set_password('Client@12345')
                u.save()
            cp = u.client_profile
            cp.company_name = company
            cp.occupation = occ
            cp.id_proof_number = f'ID-LB-80{idx}4'
            cp.save()
            clients.append(cp)

        today = timezone.localdate()
        case_specs = [
            (
                'Commercial Supply Breach Claim - Verma Logistics',
                LegalCase.Category.CORPORATE,
                LegalCase.Status.IN_PROGRESS,
                LegalCase.Priority.HIGH,
                clients[0],
                lawyers[0],
                today - timedelta(days=25),
                today + timedelta(days=10),
                'Commercial Court, Ernakulam',
                'Northstar Freight Systems',
                'Claim for breach of multi-year logistics SLA, delayed deliveries, and liquidated damages totaling INR 18,50,000.',
            ),
            (
                'Residential Property Boundary & Title Dispute',
                LegalCase.Category.PROPERTY,
                LegalCase.Status.PENDING,
                LegalCase.Priority.MEDIUM,
                clients[1],
                lawyers[1],
                today - timedelta(days=12),
                today + timedelta(days=21),
                'Munsiff Court, Kollam',
                'Ramesh Pillai',
                'Boundary demarcation and injunction petition regarding ancestral residential plot survey no. 412/B.',
            ),
            (
                'Trademark Infringement Notice - Coastal Exports',
                LegalCase.Category.IP,
                LegalCase.Status.IN_PROGRESS,
                LegalCase.Priority.URGENT,
                clients[3],
                lawyers[2],
                today - timedelta(days=18),
                today + timedelta(days=5),
                'High Court IP Division',
                'BlueWave Trading Co.',
                'Cease-and-desist and interim injunction against unauthorized use of registered CoastLine export brand mark.',
            ),
            (
                'Construction Milestone Escrow Release Settlement',
                LegalCase.Category.CIVIL,
                LegalCase.Status.COMPLETED,
                LegalCase.Priority.MEDIUM,
                clients[2],
                lawyers[1],
                today - timedelta(days=65),
                today - timedelta(days=10),
                'District Civil Court, Kochi',
                'Metro Steel Suppliers',
                'Mediated settlement reached and final release order recorded for commercial building phase II.',
            ),
            (
                'Employment Non-Solicitation Advisory Review',
                LegalCase.Category.LABOR,
                LegalCase.Status.PENDING,
                LegalCase.Priority.LOW,
                clients[0],
                None,
                today - timedelta(days=3),
                None,
                'Advisory / Pre-Litigation',
                'Former Regional Manager',
                'Review of executive employment agreement enforceability and post-termination confidentiality obligations.',
            ),
        ]

        created_cases = []
        for title, cat, status_val, prio, cl, lw, fdate, hdate, court, opp, desc in case_specs:
            case_obj, was_created = LegalCase.objects.get_or_create(
                title=title,
                client=cl,
                defaults={
                    'category': cat,
                    'status': status_val,
                    'priority': prio,
                    'assigned_lawyer': lw,
                    'created_by': admin_user,
                    'filing_date': fdate,
                    'hearing_date': hdate,
                    'court_name': court,
                    'opposing_party': opp,
                    'description': desc,
                },
            )
            created_cases.append(case_obj)
            if was_created:
                CaseActivity.objects.create(
                    case=case_obj,
                    user=admin_user,
                    action_type=CaseActivity.ActionType.CREATED,
                    description=f'Case {case_obj.case_id} registered in Legal Bridge.',
                )
                if lw:
                    CaseActivity.objects.create(
                        case=case_obj,
                        user=admin_user,
                        action_type=CaseActivity.ActionType.LAWYER_ASSIGNED,
                        description=f'Assigned to {lw.full_name}.',
                    )

        if created_cases and not CaseDocument.objects.exists():
            sample_text = (
                'SERVICE LEVEL AGREEMENT NOTICE\n'
                'Parties: Verma Logistics Pvt Ltd (Claimant) and Northstar Freight Systems (Respondent).\n'
                'Effective Date: 15 January 2026.\n'
                'Claimed Damages: INR 18,50,000 for 14 delayed interstate shipments.\n'
                'Clause 11.2 requires 15 days written cure notice prior to arbitration filing.\n'
                'Next action: Submit certified consignment receipts before the upcoming commercial hearing.'
            )
            doc = CaseDocument(
                case=created_cases[0],
                uploaded_by=admin_user,
                title='SLA Breach Demand Notice',
                category=CaseDocument.Category.CORRESPONDENCE,
                description='Formal legal demand notice sent to Northstar Freight Systems.',
                extracted_text=sample_text,
            )
            doc.file.save('sla_demand_notice.txt', ContentFile(sample_text.encode('utf-8')), save=True)
            CaseActivity.objects.create(
                case=created_cases[0],
                user=admin_user,
                action_type=CaseActivity.ActionType.DOCUMENT_UPLOADED,
                description='Uploaded sample document "SLA Breach Demand Notice".',
            )

        now = timezone.now()
        if not Appointment.objects.exists() and created_cases:
            Appointment.objects.create(
                case=created_cases[0],
                lawyer=lawyers[0],
                client=clients[0],
                title='Commercial SLA Strategy Review',
                appointment_type=Appointment.AppointmentType.CASE_REVIEW,
                scheduled_at=now + timedelta(days=2, hours=3),
                duration_minutes=45,
                location_or_link='Chambers Conference Room 2 / Video Call',
                status=Appointment.Status.CONFIRMED,
                notes='Review consignment receipts and witness affidavit draft.',
                created_by=admin_user,
            )
            Appointment.objects.create(
                case=created_cases[2],
                lawyer=lawyers[2],
                client=clients[3],
                title='Interim Injunction Hearing Preparation',
                appointment_type=Appointment.AppointmentType.COURT_HEARING,
                scheduled_at=now + timedelta(days=4, hours=1),
                duration_minutes=60,
                location_or_link='High Court Annex Room 104',
                status=Appointment.Status.SCHEDULED,
                notes='Finalize trademark registration exhibits.',
                created_by=lawyers[2].user,
            )

        self.stdout.write(self.style.SUCCESS('Legal Bridge sample data seeded successfully!'))
        self.stdout.write('Demo Credentials:')
        self.stdout.write('  Admin : admin / Admin@12345')
        self.stdout.write('  Lawyer: adv_meera / Lawyer@12345')
        self.stdout.write('  Client: client_rahul / Client@12345')
