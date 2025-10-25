from odoo import models, fields, api,_
from odoo.exceptions import ValidationError
from collections import defaultdict
import logging

_logger = logging.getLogger(__name__)

class ProformaChecklist(models.Model):
    _name = 'proforma.checklist'
    _description = 'Proforma Invoice Reviewing Checklist'
    _rec_name = 'PFC_reference'



    PFC_reference=fields.Char('Proforma Checklist Ref', required=True, copy=False, readonly=True,
                               default=lambda self: _('New'))
    supplier_id = fields.Many2one('res.partner', string='Supplier', domain=[('supplier_rank', '>', 0)])
    supplier_name_address = fields.Text(string='Supplier Name and Address', compute='_compute_supplier_info',
                                        store=True)
    proforma_invoice_id = fields.Many2one('proforma.invoices', string='Proforma Invoice')
    po_ids = fields.Many2many('purchase.order', string='Purchase Orders')

    #supplier_name = fields.Char(string='Supplier Name')
    fcy_amount = fields.Float(string='FCY Amount')
    #proforma_invoice_no = fields.Char(string='Proforma Invoice No.')
    invoice_date = fields.Date(string='Date', required=True)

    # One2many for checklist lines (table rows)
    checklist_line_ids = fields.One2many('proforma.checklist.line', 'checklist_id', string='Checklist Lines')

    submitted_by = fields.Many2one('res.users', string='Checked By', default=lambda self: self.env.user)
    approved_by = fields.Many2one('res.users', string='Approved By',default=lambda self: self.env.user)

    effective_date = fields.Date('Effective Date', default='2022-11-01')
    issue_no = fields.Char('Issue No', default='01')
    document_no = fields.Selection([
        ('DIT_PL_OF_43', 'DIT/PL/OF/43'),
        ('DIT_PL_OF_58', 'DIT/PL/OF/58'),
        ('DIT_PL_OF_39', 'DIT/PL/OF/39'),
        ('DIT_PL_OF_52', 'DIT/PL/OF/52'),
        ('DIT_PL_OF_29', 'DIT/PL/OF/29'),
    ], string='Document', default='DIT_PL_OF_58', required=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('done', 'Completed')
    ], string='State', default='draft', tracking=True)

    @api.model
    def create(self, vals):
        if vals.get('PFC_reference', _('New')) == _('New'):
            vals['PFC_reference'] = self.env['ir.sequence'].next_by_code('proforma.checklist.seq') or _('New')
        record = super().create(vals)
        # Only create initial lines if state is not 'draft' or 'done'
        if record.state not in ['draft', 'done']:
            record._update_checklist_lines()
        return record
    def action_reset_to_draft(self):
        self.write({'state': 'draft'})

    @api.depends('supplier_id')
    def _compute_supplier_info(self):
        for record in self:
            if record.supplier_id:
                record.supplier_name_address = f"{record.supplier_id.name}\n{record.supplier_id.street}\n{record.supplier_id.city}, {record.supplier_id.country_id.name}"
            else:
                record.supplier_name_address = ''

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
        templates = self.env['proforma.checklist.template.line'].search([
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
    #def _update_checklist_lines(self):
     #   self.ensure_one()
      #  if self.state == 'done':
       #     return

        #current_state = self.state
       # _logger.info("Updating checklist lines for state: %s", current_state)

        # Get existing lines for the current state only
        #existing_state_lines = self.checklist_line_ids.filtered(lambda l: l.state == current_state)
        #_logger.info("Existing lines for state %s: %s", current_state,
         #            [(l.sequence, l.name) for l in existing_state_lines])

        # Get template lines for current state
       # templates = self.env['proforma.checklist.template.line'].search([
        #    ('state', '=', current_state)
       # ], order='sequence')

        #new_lines = []
        #for template in templates:
         #   # Check if a line with the same name and state already exists
          #  existing_line = existing_state_lines.filtered(
           #     lambda l: l.name == template.name and l.state == current_state
           # )
            #if not existing_line:
             #   _logger.info("Adding new line: sequence=%d, state=%s, name=%s",
              #               template.sequence, template.state, template.name)
               # new_lines.append((0, 0, {
                #    'name': template.name,
                 #   'state': template.state,
                  #  'sequence': template.sequence,
               # }))
            #else:
             #   _logger.info("Line already exists: sequence=%d, state=%s, name=%s",
              #               template.sequence, template.state, template.name)

        #if new_lines and not self.env.context.get('skip_update', False):
         #   _logger.info("Creating %d new lines for state %s", len(new_lines), current_state)
          #  self.with_context(skip_update=True).write({'checklist_line_ids': new_lines})
           # _logger.info("Lines after update for state %s: %s", current_state,
            #             [(l.sequence, l.name) for l in
             #             self.checklist_line_ids.filtered(lambda l: l.state == current_state)])

    @api.onchange('state')
    def _onchange_state(self):
        if self.state not in ['draft', 'done'] and not self.env.context.get('skip_update', False):
            self._update_checklist_lines()
    
    #def action_submitted(self):
     #   self.ensure_one()
      #  if not self.submitted_by:
       #     self.write({'submitted_by': self.env.user.id})
        #self.write({'state': 'submitted'})
        
    def action_approved(self):
        self.ensure_one()
        if not self.approved_by:
            self.write({'approved_by': self.env.user.id})
        self.write({'state': 'approved'})
        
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

    # Computed total (if needed, but form is static)
   # @api.model
    #def create(self, vals):
     #   # Auto-create default lines based on PDF
      #  res = super().create(vals)
       # if not res.checklist_line_ids:
        #    default_lines = [
         #       (0, 0, {'sn': 1, 'description': 'Shall have Proforma invoice number & date'}),
          #      (0, 0, {'sn': 2, 'description': 'Correct multiplication of unit price x quantity (horizontal multiplication)'}),
           #     (0, 0, {'sn': 3, 'description': 'Correct vertical summation'}),
            #    (0, 0, {'sn': 4, 'description': 'Shall have unit measurement'}),
            #    (0, 0, {'sn': 5, 'description': 'Shall have country of origin'}),
             #   (0, 0, {'sn': 6, 'description': 'Shall have delivery term'}),
              #  (0, 0, {'sn': 7, 'description': 'Shall have payment term'}),
             #   (0, 0, {'sn': 8, 'description': 'Shall have validity date'}),
              #  (0, 0, {'sn': 9, 'description': 'Shall have delivery time & Shall have eight digit HS code'}),
             #   (0, 0, {'sn': 11, 'description': 'Shall have full bank address with swift code'}),
              #  (0, 0, {'sn': 12, 'description': 'Shall have full supplier address'}),
             #   (0, 0, {'sn': 13, 'description': 'Shall have our company full address'}),
             #   (0, 0, {'sn': 14, 'description': 'Shall have port of lading & destination'}),
           # ]
           # res.write({'checklist_line_ids': default_lines})
        #return res

class ProformaChecklistLine(models.Model):
    _name = 'proforma.checklist.line'
    _description = 'Checklist Line'

    #name = fields.Char('Step Name', required=True)
    checklist_id = fields.Many2one('proforma.checklist', string='Checklist')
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
    
class ProformaChecklistTemplateLine(models.Model):
    _name = 'proforma.checklist.template.line'
    _description = 'Proforma Checklist Template Line'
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
