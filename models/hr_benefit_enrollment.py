from odoo import models, fields, api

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

    def action_activate(self):
        self.state = 'active'

    def action_suspend(self):
        self.state = 'suspended'

    def action_terminate(self):
        self.state = 'terminated'

    def action_draft(self):
        self.state = 'draft'