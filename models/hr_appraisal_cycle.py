from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HrAppraisalCycle(models.Model):
    _name = 'hr.appraisal.cycle'
    _description = 'Chu kỳ đánh giá'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_start desc, name'

    name = fields.Char(string='Tên chu kỳ', required=True, tracking=True)
    date_start = fields.Date(string='Ngày bắt đầu', required=True, tracking=True)
    date_end = fields.Date(string='Ngày kết thúc', required=True, tracking=True)
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('in_progress', 'Đang đánh giá'),
        ('closed', 'Đã đóng'),
    ], string='Trạng thái', default='draft', tracking=True)
    appraisal_ids = fields.One2many('hr.appraisal', 'cycle_id', string='Phiếu đánh giá')
    appraisal_count = fields.Integer(string='Số phiếu', compute='_compute_appraisal_count')

    @api.depends('appraisal_ids')
    def _compute_appraisal_count(self):
        for cycle in self:
            cycle.appraisal_count = len(cycle.appraisal_ids)

    @api.constrains('date_start', 'date_end')
    def _check_dates(self):
        for cycle in self:
            if cycle.date_start and cycle.date_end and cycle.date_end < cycle.date_start:
                raise ValidationError("Ngày kết thúc chu kỳ đánh giá phải sau ngày bắt đầu.")

    def action_start(self):
        for cycle in self:
            if cycle.state != 'draft':
                raise ValidationError("Chỉ chu kỳ nháp mới được mở đánh giá.")
            cycle.state = 'in_progress'
            cycle.appraisal_ids.filtered(lambda app: app.state == 'draft').write({'state': 'employee_self'})

    def action_close(self):
        for cycle in self:
            if cycle.state != 'in_progress':
                raise ValidationError("Chỉ chu kỳ đang đánh giá mới được đóng.")
            cycle.state = 'closed'

    def action_view_appraisals(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Phiếu đánh giá',
            'res_model': 'hr.appraisal',
            'view_mode': 'tree,form,pivot,graph',
            'domain': [('cycle_id', '=', self.id)],
            'context': {'default_cycle_id': self.id},
        }
