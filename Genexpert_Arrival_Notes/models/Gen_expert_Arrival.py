from odoo import models, fields, api,_
from odoo.exceptions import UserError, ValidationError
from datetime import datetime
import logging

_logger = logging.getLogger(__name__)
class GenexpertArrival(models.Model):
    _name = 'genexpert.arrival'
    _description = 'Genexpert Arrival Note'
    __rec_name = 'GEA_reference'
    _inherit = ['mail.thread']


    GEA_reference = fields.Char('Gen Expert Arrival  Ref', required=True, copy=False, readonly=True,
                               default=lambda self: _('New'))
    supplier_id = fields.Many2one('res.partner', string='Received From', domain=[('supplier_rank', '>', 0)])
    state = fields.Selection([
        ('draft', 'Draft'),
        ('received', 'Received'),
        ('canceled', 'Canceled'),
    ], string='Status', default='draft', tracking=True)
    genexpert_arrival_line_ids = fields.One2many('genexpert.arrival.line', 'genexpert_arrival_id', string='line')
    arrival_date_gc = fields.Date('Arrival Date G.C', default=fields.Date.today, required=True)
    arrival_date_ec = fields.Char('Arrival Date E.C', compute='_compute_ethiopian_date', store=True)

    @api.depends('arrival_date_gc')
    def _compute_ethiopian_date(self):
        """Convert Gregorian date to Ethiopian date"""
        for record in self:
            if record.arrival_date_gc:
                try:
                    # Simple Ethiopian date conversion (basic implementation)
                    # For production, use a proper Ethiopian date library
                    gc_date = record.arrival_date_gc
                    eth_date = self._convert_to_ethiopian(gc_date)
                    record.arrival_date_ec = eth_date
                except Exception as e:
                    _logger.error("Ethiopian date conversion error: %s", e)
                    record.arrival_date_ec = "Conversion Error"
            else:
                record.arrival_date_ec = False

    def _convert_to_ethiopian(self, gc_date):
        """Basic Ethiopian date conversion - extend with proper library"""
        # This is a simplified version - implement proper conversion logic
        # Consider using python package 'ethiopian_date'
        year = gc_date.year - 8
        return f"{gc_date.day}/{gc_date.month}/{year}"

    def action_confirm_receipt(self):
        """Confirm arrival and update stock"""
        for record in self:
            if record.state == 'draft':
                if not record.genexpert_arrival_line_ids:
                    raise UserError("Cannot confirm arrival without any line items!")

                record.state = 'received'

                # Update all line states
                record.genexpert_arrival_line_ids.write({'state': 'received'})

                # Get products to update
                products = record.genexpert_arrival_line_ids.mapped('product_id')

                if products:
                    # Simply invalidate the cache to force recomputation
                    # This is safer than calling the compute method directly
                    products.invalidate_recordset([
                        'on_hand_qty',
                        'reserved_qty',
                        'available_qty',
                        'stock_status'
                    ])

                # Update arrival line remaining quantities
                for line in record.genexpert_arrival_line_ids:
                    line._compute_remaining_qty()

                # Log activity
                record.message_post(
                    body=f"Arrival confirmed with {len(record.genexpert_arrival_line_ids)} line items. "
                         f"Total quantity: {sum(record.genexpert_arrival_line_ids.mapped('quantity'))}"
                )
        return True


    #def action_confirm_receipt(self):
     #   """Confirm arrival and update stock"""
      #  for record in self:
       ##  #   if record.state == 'draft':
         # #      record.state = 'received'

                # Update all line states
             #   record.genexpert_arrival_line_ids.write({'state': 'received'})
              #  # Trigger stock computation for all products in this arrival
               # products = record.genexpert_arrival_line_ids.mapped('product_id')
               # products._compute_on_hand_qty()
                # Update arrival line remaining quantities
               # for line in record.genexpert_delivery_line_ids:
                #    if line.arrival_line_id:
                 #       line.arrival_line_id._compute_remaining_qty()
                # Log activity
               # record.message_post(body=f"Arrival confirmed with {len(record.genexpert_arrival_line_ids)} line items")
                # Log activity
                #record.message_post(body=f"Arrival confirmed. Quantity: {record.quantity}")

    #def action_confirm_receipt(self):
     #   """Confirm arrival and update stock"""
      #  for record in self:
       #     if record.state == 'draft':
        #        record.state = 'received'

                # Update all line states
               # if record.genexpert_arrival_line_ids:
                #    record.genexpert_arrival_line_ids.write({'state': 'received'})

                    # Trigger stock computation for all products in this arrival
                   # products = record.genexpert_arrival_line_ids.mapped('product_id')
                    #if products:
                        # Update product stock quantities
                     #   products._compute_stock_quantities()

                        # Also update the stock view
                       # try:
                        #    self.env['genexpert.stock'].refresh_advanced_view()
                        #except Exception:
                         #   pass  # Silently fail if stock view not ready

                    # Update arrival line remaining quantities
                   # for line in record.genexpert_arrival_line_ids:
                      #  line._compute_remaining_qty()

                # Log activity
               # record.message_post(body=f"Arrival confirmed with {len(record.genexpert_arrival_line_ids)} line items")

        #return True

    def action_cancel(self):
        """Cancel arrival and update stock"""
        for record in self:
            if record.state == 'received':
                record.state = 'canceled'
                record.genexpert_arrival_line_ids.write({'state': 'canceled'})

                # Update stock quantities
                products = record.genexpert_arrival_line_ids.mapped('product_id')
                if products:
                    products._compute_stock_quantities()
                    try:
                        self.env['genexpert.stock'].refresh_advanced_view()
                    except Exception as e:
                        _logger.warning("Could not refresh stock view: %s", e)

                record.message_post(body="Arrival canceled")
        return True

    #def action_cancel(self):
     #   """Cancel arrival and revert stock"""
      #  for record in self:
       #     if record.state == 'received':
        #        # Revert stock computation for all products
         #       products = record.genexpert_arrival_line_ids.mapped('product_id')
          #      record.genexpert_arrival_line_ids.write({'state': 'canceled'})
           #     products._compute_on_hand_qty()
          #  record.state = 'canceled'

    ##def action_cancel(self):
     #   self.write({'state': 'canceled'})
    def action_reset_draft(self):
        """Reset to draft"""
        for record in self:
            if record.state == 'canceled':
                record.genexpert_arrival_line_ids.write({'state': 'draft'})
                record.state = 'draft'

    #def action_reset_draft(self):
     #   self.write({'state': 'draft'})


    @api.model
    def create(self, vals):
        if vals.get('GEA_reference', _('New')) == _('New'):
            vals['GEA_reference'] = self.env['ir.sequence'].next_by_code('genexpert.arrival.seq') or _('New')
        #record = super().create(vals)
        return super().create(vals)





class GenexpertArrivalLine(models.Model):
    _name = 'genexpert.arrival.line'
    _description = 'Genexpert Arrival Note Line'



    product_id = fields.Many2one('genexpert.product', 'Product', required=True)
    description = fields.Char(string='Description')
    model_no = fields.Char(string='Model No', related='product_id.model_no')
    quantity = fields.Float(string='Quantity')
    unit_price = fields.Float(string='Unit Price', currency_field='currency_id' ,related='product_id.standard_price')
    total_price = fields.Monetary(string='Total Price', currency_field='currency_id', compute='_compute_total_price',
                                  store=True)
    currency_id = fields.Many2one('res.currency', string='Currency', default=lambda self: self.env.company.currency_id)
    #model_no = fields.Many2one('genexpert.product',string='Model No')
    genexpert_arrival_id = fields.Many2one('genexpert.arrival', string='Checklist')
    #remaining_qty = fields.Integer('Remaining Quantity', compute='_compute_remaining_qty')
    delivery_line_ids = fields.One2many('genexpert.delivery.line', 'arrival_line_id', string='Delivery Lines')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('received', 'Received'),
        ('canceled', 'Canceled'),
    ], string='Status', default='draft', tracking=True)

    # FIXED: Store the remaining_qty field
    remaining_qty = fields.Float(
        'Remaining Quantity',
        compute='_compute_remaining_qty',
        store=True,  # Add this to store the field in database
        readonly=True
    )

    #@api.depends('quantity', 'delivery_line_ids.quantity', 'delivery_line_ids.genexpert_delivery_id.state', 'state')
    #def _compute_remaining_qty(self):
     #   for record in self:
      #      if record.state == 'received':
       #         # Calculate total delivered quantity from all delivery lines
        #        delivered_qty = sum(record.delivery_line_ids.filtered(
         #           lambda line: line.genexpert_delivery_id.state == 'delivered'
          #      ).mapped('quantity'))
           #     record.remaining_qty = record.quantity - delivered_qty
            #else:
             #   record.remaining_qty = 0

    @api.depends('quantity', 'delivery_line_ids.quantity', 'delivery_line_ids.genexpert_delivery_id.state', 'state')
    def _compute_remaining_qty(self):
        """Compute remaining quantity based on delivered quantities"""
        for record in self:
            if record.state == 'received':
                # Calculate total delivered quantity from delivery lines linked to this arrival line
                delivered_qty = sum(record.delivery_line_ids.filtered(
                    lambda line: line.genexpert_delivery_id.state == 'delivered'
                ).mapped('quantity'))
                record.remaining_qty = record.quantity - delivered_qty
            else:
                record.remaining_qty = 0

   # @api.depends('quantity')
    #def _compute_remaining_qty(self):
     #   for record in self:
      #      if record.state == 'received':
       #         delivered_qty = sum(self.env['genexpert.delivery'].search([
        #            ('arrival_id', '=', record.id),
         #           ('state', '=', 'delivered')
          #      ]).mapped('quantity'))
           #     record.remaining_qty = record.quantity - delivered_qty
            #else:
             #   record.remaining_qty = 0


    @api.depends('quantity', 'unit_price')
    def _compute_total_price(self):
        for record in self:
            record.total_price = record.quantity * record.unit_price

