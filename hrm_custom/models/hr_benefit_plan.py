from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HrBenefitPlan(models.Model):
    _name = 'hr.benefit.plan'
    _description = 'Gói phúc lợi'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tên gói phúc lợi', required=True, tracking=True)
    benefit_type = fields.Selection([
        ('health_insurance', 'Bảo hiểm sức khỏe'),
        ('life_insurance', 'Bảo hiểm nhân thọ'),
        ('meal', 'Tiền ăn'),
        ('transport', 'Trợ cấp đi lại'),
        ('phone', 'Trợ cấp điện thoại'),
        ('sport', 'Thể thao / Gym'),
        ('other', 'Khác')
    ], string='Loại phúc lợi', required=True, default='health_insurance')
    provider = fields.Char(string='Nhà cung cấp', tracking=True)
    coverage_amount = fields.Monetary(string='Mức chi trả (Công ty hỗ trợ tối đa)', currency_field='currency_id')
    employee_contribution = fields.Float(string='% Nhân viên đóng', help='Phần trăm chi phí do nhân viên đóng', default=0.0)
    company_contribution = fields.Float(string='% Công ty đóng', help='Phần trăm chi phí do công ty đóng', default=100.0)
    eligibility_criteria = fields.Html(string='Tiêu chí đủ điều kiện')
    is_mandatory = fields.Boolean(string='Bắt buộc', help='Tất cả nhân viên đều phải tham gia', default=False)
    effective_date = fields.Date(string='Ngày có hiệu lực', default=fields.Date.today)
    expiry_date = fields.Date(string='Ngày hết hiệu lực')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    active_enrollment_count = fields.Integer(string='Đang hoạt động', compute='_compute_active_enrollment_count')

    # Ràng buộc: tổng % đóng không quá 100
    @api.constrains('employee_contribution', 'company_contribution')
    def _check_contribution(self):
        for plan in self:
            if not 0 <= plan.employee_contribution <= 100:
                raise ValidationError("Phần trăm nhân viên đóng phải nằm trong khoảng 0-100%.")
            if not 0 <= plan.company_contribution <= 100:
                raise ValidationError("Phần trăm công ty đóng phải nằm trong khoảng 0-100%.")
            if plan.employee_contribution + plan.company_contribution > 100:
                raise ValidationError("Tổng % đóng của nhân viên và công ty không được vượt quá 100%.")

    @api.constrains('coverage_amount')
    def _check_coverage_amount(self):
        for plan in self:
            if plan.coverage_amount < 0:
                raise ValidationError("Mức chi trả không được âm.")

    @api.constrains('effective_date', 'expiry_date')
    def _check_effective_dates(self):
        for plan in self:
            if plan.effective_date and plan.expiry_date and plan.expiry_date < plan.effective_date:
                raise ValidationError("Ngày hết hiệu lực phải sau ngày có hiệu lực.")

    def _compute_active_enrollment_count(self):
        grouped = self.env['hr.benefit.enrollment'].read_group(
            [('plan_id', 'in', self.ids), ('state', '=', 'active')],
            ['plan_id'],
            ['plan_id'],
        )
        counts = {row['plan_id'][0]: row['plan_id_count'] for row in grouped}
        for plan in self:
            plan.active_enrollment_count = counts.get(plan.id, 0)

    def action_view_active_enrollments(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Đăng ký đang hoạt động',
            'res_model': 'hr.benefit.enrollment',
            'view_mode': 'tree,form',
            'target': 'current',
            'domain': [
                ('plan_id', '=', self.id),
                ('state', '=', 'active'),
            ],
            'context': {
                'default_plan_id': self.id,
                'search_default_active': 1,
            },
        }

    def action_create_mandatory_enrollments(self):
        employees = self.env['hr.employee'].search([('profile_state', '=', 'active')])
        Enrollment = self.env['hr.benefit.enrollment']
        for plan in self:
            if not plan.is_mandatory:
                continue
            existing_employee_ids = set(Enrollment.search([
                ('plan_id', '=', plan.id),
                ('state', 'in', ['draft', 'active', 'suspended']),
            ]).mapped('employee_id').ids)
            vals_list = []
            for employee in employees:
                if employee.id not in existing_employee_ids:
                    vals_list.append({
                        'employee_id': employee.id,
                        'plan_id': plan.id,
                        'state': 'active',
                    })
            if vals_list:
                Enrollment.create(vals_list)
        return True

class HrBenefitDependent(models.Model):
    _name = 'hr.benefit.dependent'
    _description = 'Người phụ thuộc'
    _rec_name = 'name'

    enrollment_id = fields.Many2one('hr.benefit.enrollment', string='Đăng ký phúc lợi', required=True, ondelete='cascade')
    name = fields.Char(string='Họ và tên', required=True)
    relationship = fields.Selection([
        ('spouse', 'Vợ/chồng'),
        ('child', 'Con'),
        ('parent', 'Cha/mẹ')
    ], string='Mối quan hệ', required=True)
    date_of_birth = fields.Date(string='Ngày sinh')
    id_card = fields.Char(string='CMND/CCCD')

    @api.constrains('date_of_birth')
    def _check_date_of_birth(self):
        today = fields.Date.today()
        for dependent in self:
            if dependent.date_of_birth and dependent.date_of_birth > today:
                raise ValidationError("Ngày sinh người phụ thuộc không được lớn hơn ngày hiện tại.")
