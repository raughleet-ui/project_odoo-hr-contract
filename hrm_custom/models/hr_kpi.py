from odoo import fields, models


class HrKpi(models.Model):
    _name = 'hr.kpi'
    _description = 'Danh mục KPI'
    _order = 'category, code, name'

    name = fields.Char(string='Tên KPI', required=True)
    code = fields.Char(string='Mã KPI')
    category = fields.Selection([
        ('productivity', 'Năng suất'),
        ('quality', 'Chất lượng'),
        ('behavior', 'Hành vi'),
        ('learning', 'Học tập'),
    ], string='Nhóm KPI', required=True, default='productivity')
    description = fields.Text(string='Mô tả')
    measurement_unit = fields.Char(string='Đơn vị đo')
