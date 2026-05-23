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

    # Ràng buộc: tổng % đóng không quá 100
    @api.constrains('employee_contribution', 'company_contribution')
    def _check_contribution(self):
        for plan in self:
            if plan.employee_contribution + plan.company_contribution > 100:
                raise ValidationError("Tổng % đóng của nhân viên và công ty không được vượt quá 100%.")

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