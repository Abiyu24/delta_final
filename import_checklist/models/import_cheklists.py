
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from collections import defaultdict
import logging

_logger = logging.getLogger(__name__)

class ImportChecklist(models.Model):
    _name = 'import.checklist'
    _description = 'Import Checklist'
    _rec_name = 'IC_reference'

    IC_reference = fields.Char('Import Checklist Ref', required=True, copy=False, readonly=True,
                               default=lambda self: _('New'))
   # effective_date=fields.Date('Effective  Date', default='01/11/2022')
    effective_date = fields.Date('Effective Date', default='2022-11-01')
    issue_no=fields.Char('Issue No' ,default='01')
    document_no = fields.Selection([
        ('DIT_PL_OF_43', 'DIT/PL/OF/43'),
        ('DIT_PL_OF_58', 'DIT/PL/OF/58'),
        ('DIT_PL_OF_39', 'DIT/PL/OF/39'),
        ('DIT_PL_OF_39', 'DIT/PL/OF/39'),
        ('DIT_PL_OF_52', 'DIT/PL/OF/52'),
        ('DIT_PL_OF_29', 'DIT/PL/OF/29'),
    ], string='Document', default='DIT_PL_OF_43', required=True)
    po_ids = fields.Many2many('purchase.order', string='Purchase Orders')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('preparation', 'Purchase Preparation'),
        ('payment', 'Payment'),
        ('amendment', 'Amendment (if needed)'),
        ('shipment', 'Shipment'),
        ('clearance', 'Transit Clearance & Delivery'),
        ('post_delivery', 'Post Delivery'),
        ('done', 'Completed')
    ], string='State', default='draft', tracking=True)

    responsible_id = fields.Many2one('res.users', string='Main Responsible')
    start_date = fields.Date('Start Date')
    end_date = fields.Date('Expected End Date')
    remarks = fields.Text('General Remarks')
    completion_rate = fields.Float('Completion %', compute='_compute_completion', default=0)
    checklist_line_ids = fields.One2many('import.checklist.line', 'checklist_id', string='Steps')
    #lc_opening_checklist_id = fields.Many2one('lc.opening.checklist', string='Store Request')

    @api.depends('checklist_line_ids.is_completed')
    def _compute_completion(self):
        for rec in self:
            if rec.checklist_line_ids:
                completed = sum(1 for line in rec.checklist_line_ids if line.is_completed)
                rec.completion_rate = (completed / len(rec.checklist_line_ids)) * 100
            else:
                rec.completion_rate = 0

    @api.model
    def create(self, vals):
        if vals.get('IC_reference', _('New')) == _('New'):
            vals['IC_reference'] = self.env['ir.sequence'].next_by_code('import.checklist.seq') or _('New')
        record = super().create(vals)
        # Only create initial lines if state is not 'draft' or 'done'
        if record.state not in ['draft', 'done']:
            record._update_checklist_lines()
        return record

    @api.onchange('state')
    def _onchange_state(self):
        if self.state not in ['draft', 'done'] and not self.env.context.get('skip_update', False):
            self._update_checklist_lines()

    #def _update_checklist_lines(self):
     #   self.ensure_one()
      #  if self.state == 'done':
       #     return

        #current_state = self.state
        #_logger.info("Updating checklist lines for state: %s", current_state)

        # Get existing lines for the current state only
        #existing_state_lines = self.checklist_line_ids.filtered(lambda l: l.state == current_state)
        #_logger.info("Existing lines for state %s: %s", current_state,
         #            [(l.sequence, l.name) for l in existing_state_lines])

        # Get template lines for current state
       # templates = self.env['import.checklist.template.line'].search([
        #    ('state', '=', current_state)
       # ], order='sequence')

        # Only create new lines if none exist for this state
        #if existing_state_lines:
         #   _logger.info("Lines already exist for state %s, skipping creation", current_state)
          #  return

        #new_lines = []
        #for template in templates:
         #   _logger.info("Adding new line: sequence=%d, state=%s, name=%s", 
          #               template.sequence, template.state, template.name)
           # new_lines.append((0, 0, {
            #    'name': template.name,
             #   'state': template.state,
              #  'sequence': template.sequence,
              #  'resp_person_id': self.responsible_id.id,
           # }))


            #if new_lines and not self.env.context.get('skip_update', False):
             #   _logger.info("Creating %d new lines for state %s", len(new_lines), current_state)
            #self.with_context(skip_update=True).write({'checklist_line_ids': new_lines})
            #_logger.info("Lines after update for state %s: %s", current_state,
             #            [(l.sequence, l.name) for l in self.checklist_line_ids.filtered(lambda l: l.state == current_state)])
    def _update_checklist_lines(self):
        self.ensure_one()
        if self.state == 'done':
            return

        current_state = self.state
        _logger.info("Updating checklist lines for state: %s", current_state)

        # Get existing lines for the current state only
        existing_state_lines = self.checklist_line_ids.filtered(lambda l: l.state == current_state)
        _logger.info("Existing lines for state %s: %s", current_state,
                     [(l.sequence, l.name) for l in existing_state_lines])

        # Get template lines for current state
        templates = self.env['import.checklist.template.line'].search([
            ('state', '=', current_state)
        ], order='sequence')

        new_lines = []
        for template in templates:
            # Check if a line with the same name and state already exists
            existing_line = existing_state_lines.filtered(
                lambda l: l.name == template.name and l.state == current_state
            )
            if not existing_line:
                _logger.info("Adding new line: sequence=%d, state=%s, name=%s",
                             template.sequence, template.state, template.name)
                new_lines.append((0, 0, {
                    'name': template.name,
                    'state': template.state,
                    'sequence': template.sequence,
                    'resp_person_id': self.responsible_id.id,
                }))
            else:
                _logger.info("Line already exists: sequence=%d, state=%s, name=%s",
                             template.sequence, template.state, template.name)

        if new_lines and not self.env.context.get('skip_update', False):
            _logger.info("Creating %d new lines for state %s", len(new_lines), current_state)
            self.with_context(skip_update=True).write({'checklist_line_ids': new_lines})
            _logger.info("Lines after update for state %s: %s", current_state,
                         [(l.sequence, l.name) for l in
                          self.checklist_line_ids.filtered(lambda l: l.state == current_state)])
    def _get_checklist_lines_by_state(self):
        self.ensure_one()
        grouped = defaultdict(list)
        for line in self.checklist_line_ids.sorted('sequence'):
            grouped[line.state].append(line)
        return grouped

    #def action_cancel(self):
     #   self.write({'state': 'cancell'})
        
    def action_reset_to_draft(self):
        self.write({'state': 'draft'})

    #def _get_all_template_lines_for_report(self):
     #   """Get all template lines for the report, creating virtual lines if not existing."""
      #  self.ensure_one()
       # all_templates = self.env['import.checklist.template.line'].search([], order='sequence')
      #  existing_lines = {line.sequence: line for line in self.checklist_line_ids}
       # sequential_lines = []
       # for template in all_templates:
        #    if template.sequence in existing_lines:
         #       sequential_lines.append(existing_lines[template.sequence])
          #  else:
           #     virtual_line = self.env['import.checklist.line'].new({
            #        'name': template.name,
             #       'state': template.state,
              #      'sequence': template.sequence,
               #     'is_completed': False,
                #    'date_completed': False,
                #    'resp_person_id': False,
               #     'remarks': 'Not reached - Step beyond current state',
               #     'sig': False,
               #     'checklist_id': self.id,
              #  })
             #   sequential_lines.append(virtual_line)
      #  grouped = defaultdict(list)
      #  for line in sequential_lines:
       #     grouped[line.state].append(line)
       # return grouped
    def _get_all_template_lines_for_report(self):
        """Get all template lines for the report, creating virtual lines if not existing."""
        self.ensure_one()
        all_templates = self.env['import.checklist.template.line'].search([], order='sequence')
        existing_lines = {(line.sequence, line.state): line for line in self.checklist_line_ids}
        sequential_lines = []

        for template in all_templates:
            key = (template.sequence, template.state)
            if key in existing_lines:
                # Use existing line
                sequential_lines.append(existing_lines[key])
            else:
                # Create a proper record (not just a new() object)
                virtual_line = self.env['import.checklist.line'].create({
                    'name': template.name,
                    'state': template.state,
                    'sequence': template.sequence,
                    'is_completed': False,
                    'date_completed': False,
                    'resp_person_id': False,
                    'remarks': 'Not reached - Step beyond current state',
                    'sig': False,
                    'checklist_id': self.id,
                })
                sequential_lines.append(virtual_line)

        # Group by state
        grouped = defaultdict(list)
        for line in sequential_lines:
            grouped[line.state].append(line)
        return grouped
    def action_submit(self):
        self.ensure_one()
        current_lines = self.checklist_line_ids.filtered(lambda l: l.state == self.state)
        for line in current_lines:
            if line.is_completed and not line.resp_person_id:
                raise ValidationError(
                    _("The completed checklist step \"%s\" must have a responsible person assigned.") % line.name
                )
        state_order = ['draft', 'preparation', 'payment', 'amendment', 'shipment', 'clearance', 'post_delivery', 'done']
        current_index = state_order.index(self.state)
        if current_index < len(state_order) - 1:
            next_state = state_order[current_index + 1]
            self.state = next_state
            if next_state != 'done':
                self._update_checklist_lines()
        else:
            raise ValidationError("Checklist is already in the final state (Completed).")

    #def action_print_comprehensive_report(self):
       # return self.env.ref('import_checklist.report_import_checklist_comprehensive').report_action(self)
    #def action_print_comprehensive_report(self):
     #   try:
      #      return self.env.ref('import_checklist.report_import_checklist').report_action(self)
       # except ValueError:
        #    raise ValidationError(_("The report 'Comprehensive Import Checklist' is not properly configured. "
         #                           "Please ensure the module is upgraded and the report XML is correctly defined."))
    

class ImportChecklistLine(models.Model):
    _name = 'import.checklist.line'
    _description = 'Import Checklist Line'
    _order = 'sequence'

    checklist_id = fields.Many2one('import.checklist', string='Checklist')
    name = fields.Char('Step Name', required=True)
    is_completed = fields.Boolean('Completed',default=True)
    date_completed = fields.Date('Date Completed' ,default=lambda self: fields.Date.today())
    resp_person_id = fields.Many2one('res.users', string='Responsible Person')
    sig = fields.Binary('Signature')
    remarks = fields.Text('Remarks')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('preparation', 'Preparation'),
        ('payment', 'Payment'),
        ('amendment', 'Amendment'),
        ('shipment', 'Shipment'),
        ('clearance', 'Clearance'),
        ('post_delivery', 'Post Delivery'),
    ], string='Stage', required=True)
    sequence = fields.Integer('Sequence', default=1)

    @api.constrains('is_completed', 'date_completed', 'resp_person_id', 'sig', 'remarks')
    def _check_update_restriction(self):
        for line in self:
            if line.checklist_id.state != line.state:
                # Prevent updates to fields if the line's state is not the current checklist state
                if self.env.context.get('default_is_completed', False) != line.is_completed or \
                        self.env.context.get('default_date_completed', False) != line.date_completed or \
                        self.env.context.get('default_resp_person_id', False) != line.resp_person_id.id or \
                        self.env.context.get('default_sig', False) != line.sig or \
                        self.env.context.get('default_remarks', False) != line.remarks:
                    raise ValidationError(
                        _("You cannot update the checklist step '%s' because it belongs to a previous state (%s) "
                          "while the current state is %s. Only the current state's steps can be modified.") %
                        (line.name, line.state, line.checklist_id.state)
                    )

class ImportChecklistTemplateLine(models.Model):
    _name = 'import.checklist.template.line'
    _description = 'Import Checklist Template Line'
    _order = 'sequence'

    name = fields.Char('Step Name', required=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('preparation', 'Preparation'),
        ('payment', 'Payment'),
        ('amendment', 'Amendment'),
        ('shipment', 'Shipment'),
        ('clearance', 'Clearance'),
        ('post_delivery', 'Post Delivery'),
    ], string="Stage", required=True)
    sequence = fields.Integer(string="Sequence", default=1)

    _sql_constraints = [
        ('unique_sequence_state', 'unique(sequence, state)', 'Sequence must be unique per state!'),
    ]


class ReportImportChecklist(models.AbstractModel):
    _name = 'report.import_checklist.report_import_checklist_document'
    _description = 'Import Checklist Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['import.checklist'].browse(docids)
        state_labels = {
            'draft': 'Draft Step',
            'preparation': 'Purchase Preparation Step',
            'payment': 'Payment Step',
            'amendment': 'If there is Amendment (LC ONLY)',
            'shipment': 'Shipment Step',
            'clearance': 'Transit Clearance and Delivery Steps',
            'post_delivery': 'Post Delivery Steps'
        }
        all_lines = {doc.id: doc._get_all_template_lines_for_report() for doc in docs}
        return {
            'docs': docs,
            'state_labels': state_labels,
            'all_lines': all_lines,
        }