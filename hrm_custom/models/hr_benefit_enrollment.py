from odoo import models, fields, api
from odoo.exceptions import ValidationError

class HrBenefitEnrollment(models.Model):
    _name = 'hr.benefit.enrollment'
    _description = 'Đăng ký phúc lợi của nhân viên'
    _order = 'enrollment_date desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    employee_id = fields.Many2one('hr.employee', string='Nhân viên', required=True, tracking=True)
    plan_id = fields.Many2one('hr.benefit.plan', string='Gói phúc lợi', required=True, tracking=True)
    enrollment_date = fields.Date(string='Ngày đăng ký', default=fields.Date.today, required=True)
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('active', 'Đang hoạt động'),
        ('suspended', 'Tạm ngưng'),
        ('terminated', 'Chấm dứt')
    ], string='Trạng thái', default='draft', tracking=True)
    dependent_ids = fields.One2many('hr.benefit.dependent', 'enrollment_id', string='Người phụ thuộc')
    monthly_employee_cost = fields.Monetary(string='Chi phí hàng tháng (NV)', compute='_compute_monthly_cost', store=True, currency_field='currency_id')
    monthly_company_cost = fields.Monetary(string='Chi phí hàng tháng (CT)', compute='_compute_monthly_cost', store=True, currency_field='currency_id')
    policy_number = fields.Char(string='Số hợp đồng / Thẻ bảo hiểm')
    note = fields.Text(string='Ghi chú')
    currency_id = fields.Many2one('res.currency', related='plan_id.currency_id', store=True)

    @api.depends('plan_id.coverage_amount', 'plan_id.employee_contribution', 'plan_id.company_contribution')
    def _compute_monthly_cost(self):
        for enroll in self:
            coverage = enroll.plan_id.coverage_amount or 0.0
            emp_percent = enroll.plan_id.employee_contribution / 100.0
            comp_percent = enroll.plan_id.company_contribution / 100.0
            enroll.monthly_employee_cost = coverage * emp_percent
            enroll.monthly_company_cost = coverage * comp_percent

    @api.constrains('employee_id', 'plan_id', 'state')
    def _check_unique_active_plan(self):
        for enroll in self:
            if enroll.state not in ('active', 'suspended'):
                continue
            duplicate = self.search_count([
                ('id', '!=', enroll.id),
                ('employee_id', '=', enroll.employee_id.id),
                ('plan_id', '=', enroll.plan_id.id),
                ('state', 'in', ['active', 'suspended']),
            ])
            if duplicate:
                raise ValidationError("Nhân viên đã có đăng ký đang hoạt động/tạm ngưng cho gói phúc lợi này.")

    @api.constrains('enrollment_date', 'plan_id')
    def _check_enrollment_date_in_plan_period(self):
        for enroll in self:
            if enroll.plan_id.effective_date and enroll.enrollment_date < enroll.plan_id.effective_date:
                raise ValidationError("Ngày đăng ký không được trước ngày hiệu lực của gói phúc lợi.")
            if enroll.plan_id.expiry_date and enroll.enrollment_date > enroll.plan_id.expiry_date:
                raise ValidationError("Ngày đăng ký không được sau ngày hết hiệu lực của gói phúc lợi.")

    def action_activate(self):
        for rec in self:
            if rec.state != 'draft':
                raise ValidationError("Chỉ đăng ký ở trạng thái nháp mới được kích hoạt.")
            rec.state = 'active'

    def action_suspend(self):
        for rec in self:
            if rec.state != 'active':
                raise ValidationError("Chỉ đăng ký đang hoạt động mới được tạm ngưng.")
            rec.state = 'suspended'

    def action_terminate(self):
        for rec in self:
            if rec.state not in ('active', 'suspended'):
                raise ValidationError("Chỉ đăng ký đang hoạt động hoặc tạm ngưng mới được chấm dứt.")
            rec.state = 'terminated'

    def action_draft(self):
        for rec in self:
            if rec.state not in ('suspended', 'terminated'):
                raise ValidationError("Chỉ đăng ký tạm ngưng hoặc đã chấm dứt mới được đưa về nháp.")
            rec.state = 'draft'
