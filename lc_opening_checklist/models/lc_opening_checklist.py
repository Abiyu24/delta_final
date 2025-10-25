from email.policy import default

from odoo import models, fields, api,_
from odoo.exceptions import ValidationError
from collections import defaultdict
import logging

_logger = logging.getLogger(__name__)


class LcOpeningChecklist(models.Model):
    _name = 'lc.opening.checklist'
    _description = 'LC Opening Document Checklist'
    _rec_name = 'LCC_reference'

    LCC_reference= fields.Char(string='Reference', required=True, copy=False, default=lambda self: _('New'))  # Auto-generate seq later if needed
    supplier_id = fields.Many2one('res.partner', string='Supplier', domain=[('supplier_rank', '>', 0)])
    supplier_name_address = fields.Text(string='Supplier Name and Address', compute='_compute_supplier_info',
                                        store=True)
    po_ids = fields.Many2many('purchase.order', string='Purchase Orders')
    checklist_line_ids = fields.One2many('lc.opening.checklist.line', 'checklist_id', string='Steps')
    date = fields.Date(string='Date', required=True)
    proforma_invoice_id = fields.Many2one('proforma.invoices', string='Proforma Invoice')
    
    proforma_invoice_no = fields.Char(string='Proforma Invoice No.')
    proforma_invoice_no_date = fields.Char(string='Proforma Invoice No & Date')
    effective_date = fields.Date('Effective Date', default='2022-11-01')
    issue_no = fields.Char('Issue No', default='01')
    document_no = fields.Selection([
        ('DIT_PL_OF_43', 'DIT/PL/OF/43'),
        ('DIT_PL_OF_58', 'DIT/PL/OF/58'),
        ('DIT_PL_OF_39', 'DIT/PL/OF/39'),
        ('DIT_PL_OF_52', 'DIT/PL/OF/52'),
        ('DIT_PL_OF_29', 'DIT/PL/OF/29'),
    ], string='Document', default='DIT_PL_OF_39', required=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('done', 'Completed')
    ], string='State', default='draft', tracking=True)  # Workflow stages

    checked_by = fields.Many2one('res.users', string='Checked By',default=lambda self: self.env.user)
    checked_date = fields.Date(string='Checked Date')
    approved_by = fields.Many2one('res.users', string='Approved By', default=lambda self: self.env.user)

    @api.model
    def create(self, vals):
        if vals.get('LCC_reference', _('New')) == _('New'):
            vals['LCC_reference'] = self.env['ir.sequence'].next_by_code('lc.opening.checklist.seq') or _('New')
        record = super().create(vals)
        # Only create initial lines if state is not 'draft' or 'done'
        if record.state not in ['draft', 'done']:
            record._update_checklist_lines()
        return record
    
    def _update_checklist_lines(self):
        self.ensure_one()
        if self.state == 'done':
            return

        current_state = self.state
        _logger.info("Updating checklist lines for state: %s", current_state)

        # Get existing lines for the current state only
        existing_state_lines = self.checklist_line_ids.filtered(lambda l: l.state == current_state)
        _logger.info("Existing lines for state %s: %s", current_state,
                     [(l.sn, l.description) for l in existing_state_lines])  # FIXED: Use sn and description

        # Get template lines for current state
        templates = self.env['lc.opening.checklist.template.lines'].search([
            ('state', '=', current_state)
        ], order='sequence')

        new_lines = []
        for template in templates:
            # Check if a line with the same description and state already exists
            existing_line = existing_state_lines.filtered(
                lambda l: l.description == template.name and l.state == current_state
                # FIXED: Use description instead of name
            )
            if not existing_line:
                _logger.info("Adding new line: sequence=%d, state=%s, description=%s",
                             template.sequence, template.state, template.name)
                new_lines.append((0, 0, {
                    'description': template.name,  # FIXED: Map template name to checklist line description
                    'state': template.state,
                    'sn': template.sequence,  # FIXED: Map template sequence to checklist line sn
                }))
            else:
                _logger.info("Line already exists: sequence=%d, state=%s, description=%s",
                             template.sequence, template.state, template.name)

        if new_lines and not self.env.context.get('skip_update', False):
            _logger.info("Creating %d new lines for state %s", len(new_lines), current_state)
            self.with_context(skip_update=True).write({'checklist_line_ids': new_lines})
            _logger.info("Lines after update for state %s: %s", current_state,
                         [(l.sn, l.description) for l in
                          self.checklist_line_ids.filtered(lambda l: l.state == current_state)])

    @api.onchange('state')
    def _onchange_state(self):
        if self.state not in ['draft', 'done'] and not self.env.context.get('skip_update', False):
            self._update_checklist_lines()
            
    
    def action_reset_to_draft(self):
        self.write({'state': 'draft'})
    
    def _get_checklist_lines_by_state(self):
        self.ensure_one()
        grouped = defaultdict(list)
        for line in self.checklist_line_ids.sorted('sn'):
            grouped[line.state].append(line)
        return grouped
    def action_submit(self):
        self.ensure_one()
        current_lines = self.checklist_line_ids.filtered(lambda l: l.state == self.state)
       # for line in current_lines:
        #    if line.is_completed and not line.resp_person_id:
         #       raise ValidationError(
          #          _("The completed checklist step \"%s\" must have a responsible person assigned.") % line.name
           #     )
        state_order = ['draft', 'submitted', 'approved','done']
        current_index = state_order.index(self.state)
        if current_index < len(state_order) - 1:
            next_state = state_order[current_index + 1]
            self.state = next_state
            if next_state != 'done':
                self._update_checklist_lines()
        else:
            raise ValidationError("Checklist is already in the final state (Completed).")
        

    @api.depends('supplier_id')
    def _compute_supplier_info(self):
        for record in self:
            if record.supplier_id:
                record.supplier_name_address = f"{record.supplier_id.name}\n{record.supplier_id.street}\n{record.supplier_id.city}, {record.supplier_id.country_id.name}"
            else:
                record.supplier_name_address = ''

    @api.onchange('supplier_id')
    def _onchange_supplier(self):
        # Dynamic fetch: Auto-fill supplier bank if available
        if self.supplier_id.bank_ids:
            self.supplier_bank_address = self.supplier_id.bank_ids[0].bank_id.name + '\n' + self.supplier_id.bank_ids[
                0].acc_number

    #def action_check(self):
     #   # Button to mark as checked (sets state and fills checked_by/date)
      #  self.state = 'checked'
       # self.checked_by = self.env.user
        #self.checked_date = fields.Date.today()
        
    #def action_submitted(self):
     #   self.ensure_one()
      #  if not self.submitted_by:
       #     self.write({'submitted_by': self.env.user.id})
        #self.write({'state': 'submitted'})
       # self.schedule_activity_for_group(
        #    'custom_purchase_order.group_local_purchase_request_finance_manager',
         #   summary='Request Verified',
         #   note='The request has been verified and needs budget approval.'
       # )

   # def action_approved(self):
    #    self.ensure_one()
     #   if not self.submitted_by:
      #      self.write({'approved': self.env.user.id})
       # self.write({'state': 'approved'})
        #self.schedule_activity_for_group(
        #    'custom_purchase_order.group_local_purchase_request_finance_manager',
         #   summary='Request Verified',
          #  note='The request has been verified and needs budget approval.'
        #)


class LcOpeningChecklistLine(models.Model):
    _name = 'lc.opening.checklist.line'
    _description = 'LC Opening Checklist Line'

    # name = fields.Char('Step Name', required=True)
    checklist_id = fields.Many2one('lc.opening.checklist', string='Checklist')
    sn = fields.Integer(string='S/N')
    description = fields.Text(string='Description')
    competency = fields.Boolean(string='Competency',default=True)  # Checkbox for pass/fail
    remark = fields.Text(string='Remark')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('done', 'Completed')
    ], string='State', default='draft', tracking=True)
    sequence = fields.Integer(string="Sequence", default=1)


class LcOpeningChecklistTemplateLine(models.Model):
    _name = 'lc.opening.checklist.template.lines'
    _description = 'Lc Opening  Checklist Template Line'
    _order = 'sequence'

    name = fields.Char('Step Name', required=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('done', 'Completed')
    ], string='State', default='draft', tracking=True)
    sequence = fields.Integer(string="Sequence", default=1)

    _sql_constraints = [
        ('unique_sequence_state', 'unique(sequence, state)', 'Sequence must be unique per state!'),
    ]
