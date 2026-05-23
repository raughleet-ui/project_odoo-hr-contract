from odoo import models, fields, api

class HrTrainingPlan(models.Model):
    _name = 'hr.training.plan'
    _description = 'Kế hoạch đào tạo'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tên kế hoạch', required=True, tracking=True)
    year = fields.Integer(string='Năm', required=True, default=fields.Date.today().year)
    department_id = fields.Many2one('hr.department', string='Phòng ban')
    training_line_ids = fields.One2many('hr.training.plan.line', 'plan_id', string='Chi tiết kế hoạch')
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('approved', 'Đã duyệt'),
        ('in_progress', 'Đang thực hiện'),
        ('done', 'Hoàn thành')
    ], string='Trạng thái', default='draft', tracking=True)
    total_budget = fields.Monetary(string='Tổng ngân sách', compute='_compute_budget', store=True, currency_field='currency_id')
    approved_budget = fields.Monetary(string='Ngân sách được duyệt', currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)

    @api.depends('training_line_ids.estimated_cost')
    def _compute_budget(self):
        for plan in self:
            plan.total_budget = sum(plan.training_line_ids.mapped('estimated_cost'))

    def action_approve(self):
        self.state = 'approved'

    def action_start(self):
        self.state = 'in_progress'

    def action_done(self):
        self.state = 'done'

class HrTrainingPlanLine(models.Model):
    _name = 'hr.training.plan.line'
    _description = 'Chi tiết kế hoạch đào tạo'

    plan_id = fields.Many2one('hr.training.plan', string='Kế hoạch', required=True, ondelete='cascade')
    program_id = fields.Many2one('hr.training.program', string='Chương trình', required=True)
    estimated_cost = fields.Monetary(string='Chi phí dự kiến', currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', related='plan_id.currency_id', store=True)
    scheduled_date = fields.Date(string='Ngày dự kiến')
    note = fields.Text(string='Ghi chú')