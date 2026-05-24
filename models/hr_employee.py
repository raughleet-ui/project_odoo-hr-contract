from datetime import timedelta
from odoo import models, fields, api
from odoo.exceptions import ValidationError

class HrEmployeeExtend(models.Model):
    _inherit = "hr.employee"

    department_history_ids = fields.One2many('hr.department.history', 'employee_id', string="Lịch sử phòng ban")
    employee_code = fields.Char(
        string="Mã nhân viên",
        required=True,
        copy=False,
        readonly=True,
        default='New',
    )

    profile_state = fields.Selection([
        ('draft', 'Chờ xác nhận'),
        ('active', 'Đang hoạt động'),
        ('suspended', 'Tạm đình chỉ'),
        ('resigned', 'Đã nghỉ việc'),
    ], string="Trạng thái nhân sự", default='draft', tracking=True)

    hire_date = fields.Date(string="Ngày vào làm")
    probation_end_date = fields.Date(string="Ngày hết thử việc")
    certificate_ids = fields.One2many('hr.employee.certificate', 'employee_id', string="những ID có bằng cấp")
    emergency_contact_ids = fields.One2many('hr.emergency.contact', 'employee_id', string="danh bạ liên lạc khẩn cấp")

    tax_code = fields.Char(string="Mã số thuế TNCN")
    social_insurance_no = fields.Char(string="Số BHXH")
    health_insurance_no = fields.Char(string="Số BHYT")
    bank_account_ids = fields.One2many(
        'hr.employee.bank',
        'employee_id',
        string="Tài khoản ngân hàng"
    )
    note_internal = fields.Html(string="Ghi chú nội bộ", groups="hrm_custom.group_hrm_hr_officer,hrm_custom.group_hrm_manager,hrm_custom.group_hrm_admin")

    _sql_constraints = [
        ('employee_code_uniq', 'unique(employee_code)', 'Mã nhân viên phải là duy nhất!')
    ]

    # Dùng @api.model để tự sinh employee_code theo format EMP-YYYY-XXXX
    @api.model
    def generate_employee_code(self):
        return self.env['ir.sequence'].next_by_code('hrm_custom.employee.code')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('employee_code') or vals.get('employee_code') == 'New':
                vals['employee_code'] = self.generate_employee_code()
        return super().create(vals_list)


    def action_confirm(self):
        self.profile_state = 'active'

    def action_suspend(self):
        self.profile_state = 'suspended'

    def action_restore(self):
        self.profile_state = 'active'

    def action_resign(self):
        self.profile_state = 'resigned'
        self.env['hr.benefit.enrollment'].search([
            ('employee_id', 'in', self.ids),
            ('state', 'in', ['active', 'suspended']),
        ]).action_terminate()

    @api.constrains('probation_end_date','hire_date')
    def _check_probation_end_date(self):
        for record in self:
            if record.probation_end_date and record.hire_date:
                if record.probation_end_date <= record.hire_date:
                    raise ValidationError("Ngày kết thúc thử việc phải qua ngày vào làm chinh thức mới đuợc chấp nhận")

    @api.onchange('hire_date')
    def _onchange_hire_date(self):
        for record in self:
            if record.hire_date:
                record.probation_end_date = record.hire_date + timedelta(days=60)
            else:
                record.probation_end_date = False

class HrEmployeeCertificate(models.Model):
    _name = "hr.employee.certificate"
    _description = "HR Employee Certificate"

    name = fields.Char(string='Tên bằng cấp')

    employee_id = fields.Many2one('hr.employee', string='Nhân viên sở hữu bằng cấp')

class HrEmergencyContact(models.Model):
    _name = "hr.emergency.contact"
    _description = "Hr Emergency Contact"

    name = fields.Char(string="Tên liên lạc khẩn cấp")

    employee_id = fields.Many2one('hr.employee', string="Nhân viên sở hữu số liên hệ khẩn cấp")

class HrDepartmentHistory(models.Model):
    _name = "hr.department.history"
    _description = "HR Department History"

    employee_id = fields.Many2one('hr.employee', string='Nhân viên')
    department_id = fields.Many2one('hr.department', string='Phòng ban')
    job_id = fields.Many2one('hr.job', string='Chức vụ')
    date_from = fields.Date (string="Ngày bắt đầu",required=True)
    date_to = fields.Date(string="Ngày kết thúc")
    reason = fields.Char(string="Lý do chuyển")
    approved_by = fields.Many2one('res.users', string='Người phê duyệt')

class HrEmployeeBank(models.Model):
    _name = 'hr.employee.bank'
    _description = 'Tài khoản ngân hàng nhân viên'

    employee_id = fields.Many2one(
        'hr.employee', required=True, ondelete='cascade'
    )
    bank_id     = fields.Many2one('res.bank', string="Ngân hàng", required=True)
    acc_number  = fields.Char(string="Số tài khoản", required=True)
    acc_holder  = fields.Char(string="Chủ tài khoản")
    is_default  = fields.Boolean(string="Tài khoản chính")
