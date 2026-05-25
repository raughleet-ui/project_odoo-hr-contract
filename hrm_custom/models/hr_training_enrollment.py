from odoo import models, fields, api
from odoo.exceptions import ValidationError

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

    @api.constrains('score')
    def _check_score(self):
        for enrollment in self:
            if enrollment.score and not 0 <= enrollment.score <= 100:
                raise ValidationError("Điểm đánh giá sau đào tạo phải nằm trong khoảng 0-100.")

    @api.constrains('scheduled_date', 'completion_date')
    def _check_completion_date(self):
        for enrollment in self:
            if enrollment.scheduled_date and enrollment.completion_date and enrollment.completion_date < enrollment.scheduled_date:
                raise ValidationError("Ngày hoàn thành không được trước ngày dự kiến.")

    @api.constrains('employee_id', 'program_id', 'state')
    def _check_duplicate_active_enrollment(self):
        for enrollment in self:
            if enrollment.state in ('completed', 'failed', 'cancelled'):
                continue
            duplicate = self.search_count([
                ('id', '!=', enrollment.id),
                ('employee_id', '=', enrollment.employee_id.id),
                ('program_id', '=', enrollment.program_id.id),
                ('state', 'not in', ['completed', 'failed', 'cancelled']),
            ])
            if duplicate:
                raise ValidationError("Nhân viên đã có đăng ký chưa kết thúc cho chương trình đào tạo này.")

    def _send_confirmed_email(self):
        template = self.env.ref('hrm_custom.hr_training_enrollment_confirmed_template', raise_if_not_found=False)
        if not template:
            return False
        for enrollment in self:
            if enrollment.employee_id.work_email or enrollment.employee_id.user_id.partner_id.email:
                template.send_mail(enrollment.id, force_send=False)
        return True

    def action_confirm(self):
        for rec in self:
            if rec.state != 'draft':
                raise ValidationError("Chỉ đăng ký nháp mới được xác nhận.")
            rec.state = 'confirmed'
        self._send_confirmed_email()

    def action_start(self):
        for rec in self:
            if rec.state != 'confirmed':
                raise ValidationError("Chỉ đăng ký đã xác nhận mới được bắt đầu.")
            rec.state = 'in_progress'

    def action_complete(self):
        for rec in self:
            if rec.state != 'in_progress':
                raise ValidationError("Chỉ đăng ký đang thực hiện mới được hoàn thành.")
            rec.state = 'completed'
            rec.completion_date = rec.completion_date or fields.Date.today()

    def action_fail(self):
        for rec in self:
            if rec.state != 'in_progress':
                raise ValidationError("Chỉ đăng ký đang thực hiện mới được đánh dấu không đạt.")
            rec.state = 'failed'
            rec.completion_date = rec.completion_date or fields.Date.today()

    def action_cancel(self):
        for rec in self:
            if rec.state not in ('draft', 'confirmed'):
                raise ValidationError("Chỉ đăng ký nháp hoặc đã xác nhận mới được hủy.")
            rec.state = 'cancelled'
