from odoo import models, fields, api,_


class GenexpertDefective(models.Model):
    _name = 'genexpert.defective'
    _description = 'Genexpert Defective  Report'
    __rec_name = 'DEF_reference'
    _inherit = ['mail.thread']

   # name = fields.Char(string='Reference', readonly=True, default=lambda self: self._get_default_name())

    health_facility_id = fields.Many2one('res.partner', string='Health Facility')
    new_module_sn = fields.Char(string='New Module SN')
    defective_module_sn = fields.Char(string='Defective Module SN')
    instrument_sn = fields.Char(string='Instrument SN')
    #returned_date = fields.Date(string='Returned Date', default=fields.Date.today)
    #replacement_date = fields.Date(string='Date of Replacement')
    #case_number = fields.Char(string='Case Number')
    remark = fields.Text(string='Remark')

    DEF_reference = fields.Char('Gen Expert Defective Ref', required=True, copy=False, readonly=True,
                                default=lambda self: _('New'))
    case_number = fields.Char(string='Case Number')
    returned_date = fields.Date(string='Returned Date', default=fields.Date.today)
    replacement_date = fields.Date(string='Date of Replacement')
    genexpert_defective_line_ids = fields.One2many('genexpert.defective.line', 'genexpert_defective_id', string='line')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('replaced', 'Replaced'),
        ('closed', 'Closed')
    ], string='Status', default='draft')

    @api.model
    def create(self, vals):
        if vals.get('DEF_reference', _('New')) == _('New'):
            vals['DEF_reference'] = self.env['ir.sequence'].next_by_code('genexpert.defective.seq') or _('New')
        # record = super().create(vals)
        return super().create(vals)

    #@api.model
    #def _get_default_name(self):
     #   return self.env['ir.sequence'].next_by_code('genexpert.defective') or 'New'

    def action_submit(self):
        self.write({'state': 'submitted'})

    def action_replace(self):
        self.write({'state': 'replaced'})

    def action_close(self):
        self.write({'state': 'closed'})

    def action_draft(self):
        self.write({'state': 'draft'})
        

class GenexpertDefectiveLine(models.Model):
    _name = 'genexpert.defective.line'
    _description = 'Genexpert Defective line'

    product_id = fields.Many2one('genexpert.product', 'Product', store=True)
    model_no = fields.Char(string='Model No', related='product_id.model_no')
    quantity = fields.Integer('Quantity', required=True)
    health_facility_id = fields.Many2one('res.partner', string='Health Facility')
    new_module_sn = fields.Char(string='New Module SN')
    defective_module_sn = fields.Char(string='Defective Module SN')
    instrument_sn = fields.Char(string='Instrument SN')
    returned_date = fields.Date(string='Returned Date', default=fields.Date.today)
    replacement_date = fields.Date(string='Date of Replacement')
    case_number = fields.Char(string='Case Number')
    remark = fields.Text(string='Remark')
    genexpert_defective_id = fields.Many2one('genexpert.defective', string='line')
