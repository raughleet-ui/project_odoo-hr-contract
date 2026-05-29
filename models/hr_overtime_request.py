from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools import drop_view_if_exists


class HrOvertimeRequest(models.Model):
    _name = 'hr.overtime.request'
    _description = 'HR Overtime Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    

    date = fields.Date(required=True)
    employee_id = fields.Many2one('hr.employee', string='Nhân viên', required=True)
    department_id = fields.Many2one('hr.department', related='employee_id.department_id', store=True)
    hours_requested = fields.Float(string='Số giờ tăng ca dự kiến', required=True)
    hours_actual = fields.Float(string='Số giờ thực tế (điền sau)')
    state = fields.Selection([
        ('draft','Đơn trình'),
        ('submitted','Nộp đơn'),
        ('approved','Chấp nhận đơn'),
        ('rejected','Từ chối đơn'),
        ('done','Hoàn thành'),
    ],string='state', default='draft')
    reason = fields.Text()
    approver_id = fields.Many2one('res.users', string="Người duyệt")
    approved_date = fields.Datetime(string="Ngày duyệt")

    @api.constrains('hours_requested', 'hours_actual')
    def _check_hours(self):
        for rec in self:
            if rec.hours_requested <= 0:
                raise ValidationError('Số giờ tăng ca dự kiến phải lớn hơn 0.')
            if rec.hours_actual < 0:
                raise ValidationError('Số giờ tăng ca thực tế không được âm.')

    @api.constrains('employee_id', 'date', 'state')
    def _check_duplicate_overtime(self):
        for rec in self:
            if rec.state in ('rejected', 'done'):
                continue
            duplicate = self.search_count([
                ('id', '!=', rec.id),
                ('employee_id', '=', rec.employee_id.id),
                ('date', '=', rec.date),
                ('state', 'not in', ['rejected', 'done']),
            ])
            if duplicate:
                raise ValidationError('Nhân viên đã có yêu cầu tăng ca chưa kết thúc trong ngày này.')

    def action_submitted(self):
        for rec in self:
            if rec.state != 'draft':
                raise ValidationError('Chỉ yêu cầu tăng ca ở trạng thái nháp mới được nộp.')
            rec.state = 'submitted'

    def action_approved(self):
        for rec in self:
            if rec.state != 'submitted':
                raise ValidationError('Chỉ yêu cầu tăng ca đã nộp mới được duyệt.')
            rec.state = 'approved'
            rec.approver_id = self.env.user
            rec.approved_date = fields.Datetime.now()
        self._send_approved_email()

    def action_rejected(self):
        for rec in self:
            if rec.state != 'submitted':
                raise ValidationError('Chỉ yêu cầu tăng ca đã nộp mới được từ chối.')
            rec.state = 'rejected'

    def action_done(self):
        for rec in self:
            if rec.state != 'approved':
                raise ValidationError('Chỉ yêu cầu tăng ca đã duyệt mới được hoàn thành.')
            if rec.hours_actual <= 0:
                raise ValidationError('Cần nhập số giờ tăng ca thực tế trước khi hoàn thành.')
            rec.state = 'done'

    def _send_approved_email(self):
        template = self.env.ref('hrm_custom.hr_overtime_approved_template', raise_if_not_found=False)
        if not template:
            return False
        for rec in self:
            if rec.employee_id.work_email or rec.employee_id.user_id.partner_id.email:
                template.send_mail(rec.id, force_send=False)
        return True

class HrLeaveBalanceReport(models.Model):
    _name = 'hr.leave.balance.report'
    _description = 'Báo cáo tổng hợp số ngày phép của nhân viên theo năm'
    _auto = False

    employee_id = fields.Many2one('hr.employee', string='Nhân viên', readonly=True)
    department_id = fields.Many2one('hr.department', string='Phòng ban', readonly=True)
    leave_type_id = fields.Many2one('hr.leave.type', string='Loại phép', readonly=True)
    allocated_days = fields.Float(string='Số ngày được cấp', readonly=True)
    taken_days = fields.Float(string='Số ngày đã dùng', readonly=True)
    remaining_days = fields.Float(string='Số ngày còn lại', readonly=True)
    year = fields.Char(string='Năm', readonly=True)

    def init(self):
        drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW hr_leave_balance_report AS (
                WITH allocations AS (
                    SELECT
                        employee_id,
                        holiday_status_id AS leave_type_id,
                        EXTRACT(YEAR FROM COALESCE(date_from, create_date))::text AS year,
                        SUM(number_of_days) AS allocated_days
                    FROM hr_leave_allocation
                    WHERE state = 'validate'
                    GROUP BY employee_id, holiday_status_id, EXTRACT(YEAR FROM COALESCE(date_from, create_date))
                ),
                leaves AS (
                    SELECT
                        employee_id,
                        holiday_status_id AS leave_type_id,
                        EXTRACT(YEAR FROM COALESCE(request_date_from, date_from::date))::text AS year,
                        SUM(number_of_days) AS taken_days
                    FROM hr_leave
                    WHERE state = 'validate'
                    GROUP BY employee_id, holiday_status_id, EXTRACT(YEAR FROM COALESCE(request_date_from, date_from::date))
                )
                SELECT
                    row_number() OVER (ORDER BY allocations.employee_id, allocations.leave_type_id, allocations.year) AS id,
                    allocations.employee_id,
                    employee.department_id,
                    allocations.leave_type_id,
                    allocations.allocated_days,
                    COALESCE(leaves.taken_days, 0) AS taken_days,
                    allocations.allocated_days - COALESCE(leaves.taken_days, 0) AS remaining_days,
                    allocations.year
                FROM allocations
                JOIN hr_employee employee ON employee.id = allocations.employee_id
                LEFT JOIN leaves ON leaves.employee_id = allocations.employee_id
                    AND leaves.leave_type_id = allocations.leave_type_id
                    AND leaves.year = allocations.year
            )
        """)

class HrAttendanceExtend(models.Model):
    _inherit = 'hr.attendance'

    attendance_reason = fields.Selection([
        ('normal','Normal'),
        ('overtime','Overtime'),
        ('business_trip','Business trip')
    ], string='Loại phép')
    approved_overtime = fields.Boolean(string='Tăng ca đã được duyệt?')
    note = fields.Char(string='Ghi chú')
