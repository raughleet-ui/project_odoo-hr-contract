from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HrOvertimeRequest(models.Model):
    _name = 'hr.overtime.request'
    _description = 'HR Overtime Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    date = fields.Date(required=True)
    employee_id = fields.Many2one('hr.employee', string='Nhân viên', required=True)
    department_id = fields.Many2one('hr.department', related='employee_id.department_id', store=True)
    hours_requested = fields.Float(string='Số giờ tăng ca dự kiến')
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

    def action_submitted(self):
        for rec in self:
            if rec.state != 'draft':
                raise ValidationError('Chỉ những hợp đồng trình báo mới nộp được thôi!')
            rec.state = 'submitted'

    def action_approved(self):
        for rec in self:
            if rec.state != 'submitted':
                raise ValidationError('Hợp đồng chưa nộp không thể được chấp thuận!')
            rec.state = 'approved'

    def action_rejected(self):
        for rec in self:
            if rec.state != 'submitted':
                raise ValidationError('Hợp đồng chưa nộp không đủ điều kiện để từ chối!')
            rec.state = 'rejected'

    def action_done(self):
        for rec in self:
            if rec.state != 'approved':
                raise ValidationError('Hợp đồng chưa được duyệt để có thể được thông qua')
            rec.state = 'done'

class HrLeaveBalanceReport(models.Model):
    _name = 'hr.leave.balance.report'
    _description = 'Báo cáo tổng hợp số ngày phép của nhân viên theo năm'
    _auto = False

    employee_id = fields.Many2one('hr.employee', string='Nhân viên', readonly=True)
    department_id = fields.Many2one('hr.department', string='Phòng ban', readonly=True)
    leave_type_id = fields.Many2one('hr.leave.type', string='Loại phép', readonly=True)
    leave_state = fields.Selection([
        ('annual_leave','Annual Leave'),
        ('sick_leave','Sick Leave'),
        ('maternity_or_paternity','Maternity / Paternity'),
        ('emergency','Emergency'),
    ],string='Loại phép')

    allocated_days = fields.Float(string='Số ngày được cấp', readonly=True)
    taken_days = fields.Float(string='Số ngày đã dùng', readonly=True)
    remaining_days = fields.Float(string='Số ngày còn lại', readonly=True)
    year = fields.Char(string='Năm', readonly=True)

    def init(self):
        """ Tạo view SQL cho báo cáo """
        # Lưu ý: cần thay thế tên bảng thực tế (hr_leave, hr_leave_allocation, ...)
        query = """
               CREATE or REPLACE VIEW hr_leave_balance_report AS (
                   SELECT
                       row_number() OVER () as id,
                       employee.id as employee_id,
                       employee.department_id as department_id,
                       leave_type.id as leave_type_id,
                       SUM(allocation.number_of_days) as allocated_days,
                       COALESCE(SUM(leave.number_of_days), 0) as taken_days,
                       SUM(allocation.number_of_days) - COALESCE(SUM(leave.number_of_days), 0) as remaining_days,
                       EXTRACT(YEAR FROM allocation.date_from)::text as year
                   FROM hr_employee employee
                   JOIN hr_leave_allocation allocation ON allocation.employee_id = employee.id
                   JOIN hr_leave_type leave_type ON leave_type.id = allocation.holiday_status_id
                   LEFT JOIN hr_leave leave ON leave.employee_id = employee.id 
                       AND leave.holiday_status_id = leave_type.id
                       AND leave.state = 'validate'
                   GROUP BY employee.id, leave_type.id, EXTRACT(YEAR FROM allocation.date_from)
               )
           """
        self.env.cr.execute(query)

class HrAttendanceExtend(models.Model):
    _inherit = 'hr.attendance'

    attendance_reason = fields.Selection([
        ('normal','Normal'),
        ('overtime','Overtime'),
        ('business_trip','Business trip')
    ], string='Loại phép')
    approved_overtime = fields.Boolean(string='Tăng ca đã được duyệt?')
    note = fields.Char(string='Ghi chú')