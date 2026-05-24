from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools.float_utils import float_compare


class HrAppraisal(models.Model):
    _name = 'hr.appraisal'
    _description = 'Phiếu đánh giá hiệu suất'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'cycle_id desc, employee_id'

    cycle_id = fields.Many2one('hr.appraisal.cycle', string='Chu kỳ', required=True, ondelete='cascade', tracking=True)
    employee_id = fields.Many2one('hr.employee', string='Nhân viên', required=True, tracking=True)
    appraiser_id = fields.Many2one('res.users', string='Người đánh giá', tracking=True)
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('employee_self', 'Nhân viên tự đánh giá'),
        ('manager_review', 'Quản lý đánh giá'),
        ('hr_review', 'HR xem xét'),
        ('done', 'Hoàn tất'),
    ], string='Trạng thái', default='draft', tracking=True)
    kpi_line_ids = fields.One2many('hr.appraisal.line', 'appraisal_id', string='Chi tiết KPI')
    self_score = fields.Float(string='Điểm tự đánh giá', compute='_compute_scores', store=True)
    manager_score = fields.Float(string='Điểm quản lý', compute='_compute_scores', store=True)
    final_score = fields.Float(string='Điểm cuối cùng', compute='_compute_scores', store=True)
    final_rating = fields.Selection([
        ('excellent', 'Xuất sắc'),
        ('good', 'Tốt'),
        ('average', 'Trung bình'),
        ('below_average', 'Dưới trung bình'),
        ('unsatisfactory', 'Không đạt'),
        ('not_yet_rated', 'Chưa xếp hạng'),
    ], string='Xếp loại', compute='_compute_scores', store=True)
    employee_comment = fields.Html(string='Nhận xét nhân viên')
    manager_comment = fields.Html(string='Nhận xét quản lý')
    hr_comment = fields.Html(string='Nhận xét HR')

    _sql_constraints = [
        ('employee_cycle_uniq', 'unique(cycle_id, employee_id)', 'Mỗi nhân viên chỉ có một phiếu đánh giá trong một chu kỳ.'),
    ]

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        for appraisal in self:
            appraisal.appraiser_id = appraisal.employee_id.parent_id.user_id

    @api.depends('kpi_line_ids.weight', 'kpi_line_ids.self_score', 'kpi_line_ids.manager_score')
    def _compute_scores(self):
        for appraisal in self:
            total_weight = sum(appraisal.kpi_line_ids.mapped('weight'))
            self_total = 0.0
            manager_total = 0.0

            if total_weight:
                for line in appraisal.kpi_line_ids:
                    weight_ratio = line.weight / total_weight
                    self_total += line.self_score * weight_ratio
                    manager_total += line.manager_score * weight_ratio

            appraisal.self_score = self_total
            appraisal.manager_score = manager_total
            appraisal.final_score = manager_total or self_total
            appraisal.final_rating = appraisal._get_rating(appraisal.final_score)

    @api.constrains('kpi_line_ids', 'kpi_line_ids.weight')
    def _check_total_weight(self):
        for appraisal in self:
            if not appraisal.kpi_line_ids:
                continue
            total_weight = sum(appraisal.kpi_line_ids.mapped('weight'))
            if float_compare(total_weight, 100.0, precision_digits=2) != 0:
                raise ValidationError("Tổng trọng số KPI của phiếu đánh giá phải bằng 100%.")

    def _get_rating(self, score):
        if not self.kpi_line_ids:
            return 'not_yet_rated'
        if score >= 4.5:
            return 'excellent'
        if score >= 3.5:
            return 'good'
        if score >= 2.5:
            return 'average'
        if score >= 1.5:
            return 'below_average'
        if score >= 0:
            return 'unsatisfactory'
        
        return False

    def _check_weight_before_submit(self):
        for appraisal in self:
            if not appraisal.kpi_line_ids:
                raise ValidationError("Phiếu đánh giá phải có ít nhất một dòng KPI.")
            total_weight = sum(appraisal.kpi_line_ids.mapped('weight'))
            if float_compare(total_weight, 100.0, precision_digits=2) != 0:
                raise ValidationError("Tổng trọng số KPI của phiếu đánh giá phải bằng 100%.")

    def action_start_self_assessment(self):
        for appraisal in self:
            if appraisal.state != 'draft':
                raise ValidationError("Chỉ phiếu nháp mới được chuyển sang tự đánh giá.")
            appraisal.state = 'employee_self'

    def action_submit_self_assessment(self):
        self._check_weight_before_submit()
        for appraisal in self:
            if appraisal.state != 'employee_self':
                raise ValidationError("Chỉ phiếu ở bước nhân viên tự đánh giá mới được gửi quản lý.")
            appraisal.state = 'manager_review'

    def action_submit_manager_review(self):
        self._check_weight_before_submit()
        for appraisal in self:
            if appraisal.state != 'manager_review':
                raise ValidationError("Chỉ phiếu ở bước quản lý đánh giá mới được gửi HR.")
            appraisal.state = 'hr_review'

    def action_done(self):
        self._check_weight_before_submit()
        for appraisal in self:
            if appraisal.state != 'hr_review':
                raise ValidationError("Chỉ phiếu ở bước HR xem xét mới được hoàn tất.")
            appraisal.state = 'done'

    @api.model
    def _cron_send_self_assessment_reminder(self):
        today = fields.Date.today()
        reminder_date = fields.Date.add(today, days=7)
        appraisals = self.search([
            ('state', '=', 'employee_self'),
            ('cycle_id.state', '=', 'in_progress'),
            ('cycle_id.date_end', '>=', today),
            ('cycle_id.date_end', '<=', reminder_date),
        ])
        template = self.env.ref('hrm_custom.hr_appraisal_self_reminder_template', raise_if_not_found=False)
        if template:
            for appraisal in appraisals:
                if appraisal.employee_id.work_email or appraisal.employee_id.user_id.partner_id.email:
                    template.send_mail(appraisal.id, force_send=False)
        return True


class HrAppraisalLine(models.Model):
    _name = 'hr.appraisal.line'
    _description = 'Chi tiết KPI đánh giá'
    _order = 'appraisal_id, id'

    appraisal_id = fields.Many2one('hr.appraisal', string='Phiếu đánh giá', required=True, ondelete='cascade')
    kpi_id = fields.Many2one('hr.kpi', string='KPI', required=True)
    target = fields.Float(string='Mục tiêu')
    actual = fields.Float(string='Thực tế')
    weight = fields.Float(string='Trọng số (%)', default=0.0)
    self_score = fields.Float(string='Tự chấm')
    manager_score = fields.Float(string='Quản lý chấm')
    note = fields.Text(string='Ghi chú')

    @api.constrains('weight', 'self_score', 'manager_score')
    def _check_values(self):
        for line in self:
            if line.weight < 0 or line.weight > 100:
                raise ValidationError("Trọng số KPI phải nằm trong khoảng 0-100%.")
            if line.self_score and not 1 <= line.self_score <= 5:
                raise ValidationError("Điểm tự chấm phải nằm trong khoảng 1-5.")
            if line.manager_score and not 1 <= line.manager_score <= 5:
                raise ValidationError("Điểm quản lý chấm phải nằm trong khoảng 1-5.")
