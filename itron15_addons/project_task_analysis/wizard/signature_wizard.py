# -*- coding: utf-8 -*-

from datetime import datetime

from odoo import models, fields, tools, _, api, Command
from odoo.exceptions import ValidationError


class ProjectContractRequest(models.Model):
    _name = 'project.digital.sign'

    signature = fields.Binary('sign')
    contract_id = fields.Many2one('project.contract.request')

    def button_approve(self):
        """button for sign and approve"""
        if self.signature:
            self.contract_id.write({
                'state': 'approve'
            })
            self.contract_id.send_mail()
        else:
            raise ValidationError('Signature is required')

    def sign(self):
        """button for sign only"""
        if self.signature:
            self.contract_id.write({
                'state': 'sign'
            })
        else:
            raise ValidationError('Signature is required')
