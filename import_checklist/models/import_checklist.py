from odoo import models, fields, api,_
from odoo.exceptions import ValidationError
from collections import defaultdict


class ImportChecklist(models.Model):
    _name = 'import.checklist'
    _description = 'Import Checklist'
    _rec_name = 'IC_reference'  # Display name for records

    IC_reference = fields.Char('Import Checklist Ref', required=True, copy=False, readonly=True,default=lambda self: _('New'))
    #po_id = fields.Many2one('purchase.order', string='Purchase Order')
    po_ids = fields.Many2many('purchase.order', string='Purchase Orders')# Actual link
    state = fields.Selection([
        ('preparation', 'Purchase Preparation'),
        ('payment', 'Payment'),
        ('amendment', 'Amendment (if needed)'),
        ('shipment', 'Shipment'),
        ('clearance', 'Transit Clearance & Delivery'),
        ('post_delivery', 'Post Delivery'),
        ('done', 'Completed')
    ], string='State', default='preparation', tracking=True)  # Workflow stages

    responsible_id = fields.Many2one('res.users', string='Main Responsible')  # Assign user
    start_date = fields.Date('Start Date')
    end_date = fields.Date('Expected End Date')
    name = fields.Char('Step Name', required=True)
    resp_person_id = fields.Many2one('res.users', string='Responsible Person')

    # Checklist steps as computed or separate lines (use One2many for dynamic steps)
    checklist_line_ids = fields.One2many('import.checklist.line', 'checklist_id', string='Steps')
    remarks = fields.Text('General Remarks')
    sequence = fields.Integer('Sequence', default=1)
    is_completed = fields.Boolean('Completed')
    date_completed = fields.Date('Date Completed')
    sig = fields.Binary('Signature')

    #@api.depends('checklist_line_ids.is_completed')
    #def _compute_completion(self):
     #   for rec in self:
      #      rec.completion_rate = 100 if all(line.is_completed for line in rec.checklist_line_ids) else 0
    completion_rate = fields.Float('Completion %', compute='_compute_completion' , default=True )
    checklist_line_ids = fields.One2many('import.checklist.line', 'checklist_id', string='Checklist Lines')

    def _get_grouped_checklist_lines(self):
        """Groups checklist lines by their state."""
        self.ensure_one()
        grouped = {}
        for line in sorted(self.checklist_line_ids, key=lambda l: (l.state, l.sequence)):
           grouped.setdefault(line.state, []).append(line)
        return grouped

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
        return super().create(vals)

    @api.model_create_multi
    def create(self, vals_list):
       records = super().create(vals_list)
       for record in records:
         record._update_checklist_lines()
       return records

    @api.onchange('state')
    def _onchange_state(self):
        """Update checklist lines when the state changes."""
        self._update_checklist_lines()

    def _update_checklist_lines(self):
        """Helper method to update checklist lines based on the current state."""
        self.ensure_one()
        # Clear existing lines
        self.checklist_line_ids.unlink()
        # Fetch template lines for the current state
        template_lines = self.env['import.checklist.template.line'].search([
            ('state', '=', self.state)
        ], order="sequence")
        # Create new checklist lines
        checklist_lines = [(0, 0, {
            'name': template.name,
            'state': template.state,
            'sequence': template.sequence,
            'resp_person_id': self.responsible_id.id,
        }) for template in template_lines]
        self.checklist_line_ids = checklist_lines
        
    

   # def _get_grouped_checklist_lines(self):
        ##"""Groups checklist lines by 'state'"""
        #self.ensure_one()
       # grouped = defaultdict(list)
        #for line in self.checklist_line_ids:
       #     grouped[line.state].append(line)
      #  return dict(grouped)
    @api.depends('checklist_line_ids.is_completed')
    def _compute_completion(self):
       for rec in self:
            if rec.checklist_line_ids:
                completed = sum(1 for line in rec.checklist_line_ids if line.is_completed)
                rec.completion_rate = (completed / len(rec.checklist_line_ids)) * 100
            else:
                rec.completion_rate = 0

    @api.depends('checklist_line_ids.is_completed')
    def _compute_completion(self):
        for rec in self:
            if rec.checklist_line_ids:
                completed = sum(1 for line in rec.checklist_line_ids if line.is_completed)
                rec.completion_rate = (completed / len(rec.checklist_line_ids)) * 100
            else:
                rec.completion_rate = 0


    def _get_all_checklist_lines_sorted(self):
        """Get all checklist lines sorted by sequence"""
        self.ensure_one()
        return self.checklist_line_ids.sorted(key=lambda x: x.sequence)

    def _get_checklist_lines_by_state(self):
        """Get checklist lines grouped by state for the report"""
        self.ensure_one()
        grouped = defaultdict(list)
        for line in self.checklist_line_ids.sorted(key=lambda x: x.sequence):
            grouped[line.state].append(line)
        return dict(grouped)



    def action_submit(self):
        """Handle state transitions for Submit buttons."""
        self.ensure_one()
        state_order = [
            'preparation', 'payment', 'amendment', 'shipment',
            'clearance', 'post_delivery', 'done'
        ]
        current_index = state_order.index(self.state)
        if current_index < len(state_order) - 1:

            # ✅ Validation: For completed lines, responsible person must be set
           for line in self.checklist_line_ids:
                if line.is_completed and not line.resp_person_id:
                   raise ValidationError(
                       _("The completed checklist step \"%s\" must have a responsible person assigned.") % line.name
                  )

            # ✅ Move to the next state
           self.state = state_order[current_index + 1]
           self._update_checklist_lines()
        else:
            raise ValidationError("Checklist is already in the final state (Completed).")
    #def action_submit(self):
     #   """Allow submission to the next stage even if some checklist lines are incomplete.
      #  Still enforce that completed lines must have a responsible person.
       # """
        #self.ensure_one()
       # state_order = [
        #    'preparation', 'payment', 'amendment', 'shipment',
         #   'clearance', 'post_delivery', 'done'
       # ]
        #current_index = state_order.index(self.state)

       # if current_index < len(state_order) - 1:
        #    # ✅ Validation: Only validate that any completed step has a responsible person
         #   missing_resp_lines = [
          #      line.name for line in self.checklist_line_ids
           #     if line.is_completed and not line.resp_person_id
            #]
           #f missing_resp_lines:
            #    raise ValidationError(
             #       _("The following completed steps must have a responsible person assigned:\n- %s") %
              #      "\n- ".join(missing_resp_lines)
               # )

            # ✅ Proceed to next stage
           # self.state = state_order[current_index + 1]
            #self._update_checklist_lines()
        #else:
         #   raise ValidationError(_("Checklist is already in the final state (Completed)."))

    #@api.model
    #def _get_report_values(self, docids, data=None):
     #   docs = self.env['import.checklist'].browse(docids)
      #  return {
       #     'docs': docs,
        #    'grouped_lines': {doc.id: doc._get_grouped_checklist_lines() for doc in docs},
        #}


class ImportChecklistLine(models.Model):
    _name = 'import.checklist.line'
    _description = 'Import Checklist Line'

    checklist_id = fields.Many2one('import.checklist', string='Checklist')
    name = fields.Char('Step Name', required=True)  # e.g., "1. Purchase Order receiving and checking"
    is_completed = fields.Boolean('Completed')
    date_completed = fields.Date('Date Completed')
    resp_person_id = fields.Many2one('res.users', string='Responsible Person')
    sig = fields.Binary('Signature')  # Upload image/PDF for sig
    remarks = fields.Text('Remarks')
    state = fields.Selection(related='checklist_id.state', string='Stage', readonly=True)
    sequence = fields.Integer('Sequence', default=1)



    
class ImportChecklistTemplateLine(models.Model):
    _name = 'import.checklist.template.line'
    _description = 'Import Checklist Template Line'

    name = fields.Char('Step Name', required=True)
    state = fields.Selection([
        ('preparation', 'Preparation'),
        ('payment', 'Payment'),
        ('amendment', 'Amendment'),
        ('shipment', 'Shipment'),
        ('clearance', 'Clearance'),
        ('post_delivery', 'Post Delivery'),
    ], string="Stage", required=True)
    sequence = fields.Integer(string="Sequence", default=1)

    def is_current_state_editable(self):
        """Check if this line is editable based on current checklist state"""
        self.ensure_one()
        return self.state == self.checklist_id.state


class ReportImportChecklist(models.AbstractModel):
    _name = 'report.import_checklist.report_import_checklist_document'
    _description = 'Import Checklist Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['import.checklist'].browse(docids)
        return {
            'docs': docs,
            'all_lines': {doc.id: doc._get_checklist_lines_by_state() for doc in docs},
        }

    #@api.model
    #def _get_report_values(self, docids, data=None):
     #   docs = self.env['import.checklist'].browse(docids)
      #  return {
       #     'docs': docs,
        #    'all_lines': {doc.id: doc._get_all_checklist_lines_sorted() for doc in docs},
        #}

   