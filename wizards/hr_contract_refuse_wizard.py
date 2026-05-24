from odoo import models, fields, _
from odoo.exceptions import ValidationError


class RejectContractWizard(models.TransientModel):
    _name = 'reject.contract.wizard'
    _description = 'Reject Contract Wizard'

    reason = fields.Text(string='Lý do', required=True)

    def action_reject(self):
        # lấy model và id đang hoạt động tức hr.contract và id của nó.
        active_model = self.env.context.get('active_model')
        active_id = self.env.context.get('active_id')
        # kiểm tra mở đúng id hay không
        if active_model != 'hr.contract' or not active_id:
            raise ValidationError('popup này chỉ chấp nhận hr.contract model và id.')
        # Dùng browse để lấy đối tượng hợp đồng với ID
        contract = self.env['hr.contract'].browse(active_id)

        # 1. Lưu lý do vào contract (nếu cần)
        contract.write({'reject_reason': self.reason})

        # 2. Gửi email thông báo
        template = self.env.ref('hrm_custom.contract_reject_email_template', raise_if_not_found=False)
        if template:
            template.send_mail(contract.id, force_send=False)

        # 3. Thêm ghi chú vào chatter
        contract.message_post(body="Từ chối với lý do: %s" % self.reason)
        # 4. Cập nhật trạng thái state
        contract.write({'state':'expired'})

        # 5. Đóng popup wizard
        return {'type': 'ir.actions.act_window_close'}
