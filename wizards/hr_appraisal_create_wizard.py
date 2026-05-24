from odoo import fields, models
from odoo.exceptions import ValidationError


class HrAppraisalCreateWizard(models.TransientModel):
    _name = 'hr.appraisal.create.wizard'
    _description = 'Tạo hàng loạt phiếu đánh giá'

    cycle_id = fields.Many2one('hr.appraisal.cycle', string='Chu kỳ', required=True)
    department_id = fields.Many2one('hr.department', string='Phòng ban')

    def action_create_appraisals(self):
        self.ensure_one()
        domain = [('profile_state', '=', 'active')]
        if self.department_id:
            domain.append(('department_id', '=', self.department_id.id))

        employees = self.env['hr.employee'].search(domain)
        if not employees:
            raise ValidationError("Không tìm thấy nhân viên active phù hợp để tạo phiếu đánh giá.")

        kpis = self.env['hr.kpi'].search([])
        if not kpis:
            raise ValidationError("Chưa có danh mục KPI. Vui lòng tạo KPI trước khi tạo phiếu đánh giá.")

        existing_employee_ids = set(self.env['hr.appraisal'].search([
            ('cycle_id', '=', self.cycle_id.id),
            ('employee_id', 'in', employees.ids),
        ]).mapped('employee_id').ids)

        base_weight = round(100.0 / len(kpis), 2)
        weights = [base_weight] * len(kpis)
        weights[-1] = round(100.0 - sum(weights[:-1]), 2)

        vals_list = []
        for employee in employees:
            if employee.id in existing_employee_ids:
                continue
            line_commands = []
            for index, kpi in enumerate(kpis):
                line_commands.append((0, 0, {
                    'kpi_id': kpi.id,
                    'weight': weights[index],
                }))
            vals_list.append({
                'cycle_id': self.cycle_id.id,
                'employee_id': employee.id,
                'appraiser_id': employee.parent_id.user_id.id,
                'state': 'employee_self' if self.cycle_id.state == 'in_progress' else 'draft',
                'kpi_line_ids': line_commands,
            })

        if vals_list:
            self.env['hr.appraisal'].create(vals_list)

        return {
            'type': 'ir.actions.act_window',
            'name': 'Phiếu đánh giá',
            'res_model': 'hr.appraisal',
            'view_mode': 'tree,form,pivot,graph',
            'domain': [('cycle_id', '=', self.cycle_id.id)],
            'context': {'default_cycle_id': self.cycle_id.id},
        }
