from odoo import models, fields, api

class HrTrainingProgram(models.Model):
    _name = 'hr.training.program'
    _description = 'Chương trình đào tạo'
    _order = 'name'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tên chương trình', required=True, tracking=True)
    image_128 = fields.Image(string='Ảnh chương trình', max_width=128, max_height=128)
    code = fields.Char(string='Mã chương trình', tracking=True, default=lambda self: self.env['ir.sequence'].next_by_code('hr.training.program'))
    category = fields.Selection([
        ('onboarding', 'Onboarding'),
        ('technical', 'Kỹ thuật'),
        ('soft_skill', 'Kỹ năng mềm'),
        ('compliance', 'Tuân thủ'),
        ('leadership', 'Lãnh đạo')
    ], string='Danh mục', required=True, default='technical')
    duration_hours = fields.Float(string='Thời lượng (giờ)', default=0.0)
    provider = fields.Char(string='Đơn vị đào tạo')
    cost = fields.Monetary(string='Chi phí', currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    material_ids = fields.Many2many('ir.attachment', string='Tài liệu đính kèm')
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('published', 'Đã xuất bản'),
        ('archived', 'Lưu trữ')
    ], string='Trạng thái', default='draft', tracking=True)
    description = fields.Html(string='Mô tả chương trình')

    def action_publish(self):
        self.state = 'published'

    def action_archive(self):
        self.state = 'archived'

    def action_draft(self):
        self.state = 'draft'
