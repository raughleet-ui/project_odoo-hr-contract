from odoo import models, fields, api

class HrTrainingEnrollment(models.Model):
    _name = 'hr.training.enrollment'
    _description = 'Đăng ký tham gia khóa học'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'scheduled_date desc'

    employee_id = fields.Many2one('hr.employee', string='Nhân viên', required=True, tracking=True)
    program_id = fields.Many2one('hr.training.program', string='Chương trình', required=True, tracking=True)
    plan_id = fields.Many2one('hr.training.plan', string='Kế hoạch đào tạo')
    scheduled_date = fields.Date(string='Ngày dự kiến', default=fields.Date.today)
    completion_date = fields.Date(string='Ngày hoàn thành')
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('confirmed', 'Đã xác nhận'),
        ('in_progress', 'Đang thực hiện'),
        ('completed', 'Hoàn thành'),
        ('failed', 'Không đạt'),
        ('cancelled', 'Hủy')
    ], string='Trạng thái', default='draft', tracking=True)
    score = fields.Float(string='Điểm đánh giá', help='Điểm số sau đào tạo (0-100)')
    certificate_issued = fields.Boolean(string='Đã cấp chứng chỉ')
    trainer_feedback = fields.Html(string='Phản hồi từ giảng viên')
    employee_feedback = fields.Html(string='Phản hồi từ học viên')
    cost_actual = fields.Monetary(string='Chi phí thực tế', currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)

    def action_confirm(self):
        self.state = 'confirmed'

    def action_start(self):
        self.state = 'in_progress'

    def action_complete(self):
        self.state = 'completed'

    def action_fail(self):
        self.state = 'failed'

    def action_cancel(self):
        self.state = 'cancelled'