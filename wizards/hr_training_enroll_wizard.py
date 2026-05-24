from odoo import fields, models


class HrTrainingEnrollWizard(models.TransientModel):
    _name = 'hr.training.enroll.wizard'
    _description = 'Đăng ký đào tạo hàng loạt'

    program_id = fields.Many2one('hr.training.program', string='Chương trình', required=True)
    employee_ids = fields.Many2many(
        'hr.employee',
        string='Nhân viên',
        domain="[('profile_state', '=', 'active')]",
        required=True,
    )
    plan_id = fields.Many2one('hr.training.plan', string='Kế hoạch đào tạo')
    scheduled_date = fields.Date(string='Ngày dự kiến', default=fields.Date.today, required=True)
    confirm_enrollment = fields.Boolean(string='Xác nhận ngay')

    def action_create_enrollments(self):
        self.ensure_one()
        Enrollment = self.env['hr.training.enrollment']
        vals_list = []
        for employee in self.employee_ids:
            existing = Enrollment.search_count([
                ('employee_id', '=', employee.id),
                ('program_id', '=', self.program_id.id),
                ('state', 'not in', ['completed', 'failed', 'cancelled']),
            ])
            if existing:
                continue
            vals_list.append({
                'employee_id': employee.id,
                'program_id': self.program_id.id,
                'plan_id': self.plan_id.id,
                'scheduled_date': self.scheduled_date,
            })

        enrollments = Enrollment.create(vals_list) if vals_list else Enrollment
        if enrollments and self.confirm_enrollment:
            enrollments.action_confirm()

        return {
            'type': 'ir.actions.act_window',
            'name': 'Đăng ký đào tạo',
            'res_model': 'hr.training.enrollment',
            'view_mode': 'tree,calendar,form',
            'target': 'current',
            'domain': [('id', 'in', enrollments.ids)],
        }
