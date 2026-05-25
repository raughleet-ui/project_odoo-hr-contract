from datetime import timedelta

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HrContractCustom(models.Model):
    _inherit = 'hr.contract'

    renewal_reminder_sent = fields.Boolean(string="đã gửi nhắc gia hạn", default=False)
    reject_reason = fields.Text(string='Lý do từ chối')


    contract_type_id = fields.Many2one('hr.contract.type', string="Loại hợp đồng")
    state = fields.Selection(
        selection_add=[
            ('draft', 'Đơn trình'),
            ('submitted', 'Cần nộp'),
            ('hr_approved', 'HR duyệt'),
            ('legal_approved', 'Pháp chế duyệt'),
            ('signed', 'Xác nhận ký'),
            ('expired', 'Hết hạn'),
            ('terminated', 'Hủy'),
        ],
        ondelete={
            'submitted': 'set default',
            'hr_approved': 'set default',
            'legal_approved': 'set default',
            'signed': 'set default',
            'expired': 'set default',
            'terminated': 'set default',
        },
    )
    approver_hr_id =	fields.Many2one('res.users', string="Người duyệt HR")
    approver_legal_id = fields.Many2one('res.users',string="Người duyệt pháp chế")
    sign_date = fields.Date(string="Ngày ký")
    attachment_ids = fields.Many2many(
        'ir.attachment',
        relation='hr_contract_ir_attachment_rel',
        column1='hr_contract',
        column2='ir_attachment',
        string="File đính kèm")
    allowance_ids = fields.One2many('hr.contract.allowance','contract_id', string="Phụ cấp")
    renewal_reminder_date = fields.Date(
        string="Ngày nhắc gia hạn",
        compute="_compute_renewal_reminder_date",
        store=True,
    )

    terms_html = fields.Html(string="Điều khoản hợp đồng", sanitize=True)

    total_allowance = fields.Float(string='Tổng phụ cấp', compute='_compute_total_allowance', store=True)

    @api.depends('allowance_ids.amount')
    def _compute_total_allowance(self):
        for contract in self:
            contract.total_allowance = sum(contract.allowance_ids.mapped('amount'))

    @api.depends('date_end')
    def _compute_renewal_reminder_date(self):
        for contract in self:
            contract.renewal_reminder_date = contract.date_end - timedelta(days=30) if contract.date_end else False

    # Dùng ir.cron để tự động chuyển Signed → Expired khi date_end < today
    @api.model
    def _cron_expire_contracts(self):
        records = self.search([
            ('state', '=', 'signed'),
            ('date_end','<',fields.Date.today()),
        ])
        for rec in records:
            rec.write({'state': 'expired'})
        return True


    # Gửi email nhắc gia hạn trước 30 ngày (renewal_reminder_date)
    @api.model
    def send_contract_expiry_reminder(self):
        template = self.env.ref('hrm_custom.hr_contract_expiry_reminder_template', raise_if_not_found=False)
        if not template:
            return False

        today = fields.Date.today()
        contracts = self.search([
            ('state', '=', 'signed'),
            ('date_end', '>=', today),
            ('date_end', '<=', today + timedelta(days=30)),
            ('renewal_reminder_sent', '=', False),
        ])
        for contract in contracts:
            template.send_mail(contract.id, force_send=False)
            contract.renewal_reminder_sent = True
        return True

    def action_submitted(self):
        for rec in self:
            if rec.state != 'draft':
                raise ValidationError('Chỉ những hợp đồng nháp mới có thể nộp được')
            rec.state = 'submitted'

    def action_hr_approved(self):
        for rec in self:
            if rec.state != 'submitted':
                raise ValidationError('Chỉ những hợp đồng đã nộp mới được nhận sự chấp thuật của HR')
            rec.state = 'hr_approved'

    def action_legal_approved(self):
        for rec in self:
            if rec.state != 'hr_approved':
                raise ValidationError('Chỉ những hợp đồng đã được chấp thuật bởi HR mới được chấp thuận bởi luật pháp.')
            rec.state = 'legal_approved'

    def action_signed(self):
        for rec in self:
            if rec.state != 'legal_approved':
                raise ValidationError('Chỉ những hợp đồng đã được chấp thuật bởi luật pháp mới được ký.')
            rec.state = 'signed'

    def action_terminated(self):
        for rec in self:
            if rec.state != 'expired':
                raise ValidationError('Chỉ những hợp đồng đã hết hạn mới được hủy bỏ.')
            rec.state = 'terminated'

class HrContractAllowance(models.Model):
    _name = 'hr.contract.allowance'
    _description = 'HR Contract Allowance'

    contract_id = fields.Many2one('hr.contract', required=True)
    allowance_type_id = fields.Many2one('hr.allowance.type', required=True)
    amount = fields.Float(required=True)
    is_taxable = fields.Boolean(string="Tính thuế?")
    note = fields.Char()

class HrAllowanceType(models.Model):
    _name = 'hr.allowance.type'
    _description = 'Loại phụ cấp'

    name = fields.Char(string='Tên loại phụ cấp', required=True)
    code = fields.Char(string='Mã', required=True)
    description = fields.Text(string='Mô tả')
