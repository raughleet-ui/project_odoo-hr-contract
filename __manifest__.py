# -*- coding: utf-8 -*-
{
    'name': "hrm_custom",
    'summary': "Short (1 phrase/line) summary of the module's purpose",
    'description': """
Long description of module's purpose
    """,
    'sequence': -500,
    'author': "HuuHoangChinh",
    'website': "https://www.yourcompany.com",
    'category': 'Uncategorized',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['base','hr','hr_skills','hr_contract', 'hr_holidays', 'hr_attendance', 'mail'],

    'data': [
        'security/hr_security.xml',
        'security/ir.model.access.csv',
        'data/hr_cron_jobs.xml',
        'data/hr_mail_templates.xml',
        'data/hr_kpi_data.xml',
        'wizards/reject_contract_wizard_view.xml',
        'wizards/hr_appraisal_create_wizard_view.xml',
        'wizards/hr_training_enroll_wizard_view.xml',

        'views/hr_employee_views.xml',
        'views/hr_contract_views.xml',
        'views/hr_overtime_views.xml',
        'views/hr_kpi_views.xml',
        'views/hr_appraisal_views.xml',
        'views/hr_recruitment_views.xml',
        'views/hr_training_views.xml',
        'views/hr_dashboard_views.xml',
        'views/hr_benefit_views.xml',
        'views/hrm_menu.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}

