from odoo import models, fields, api,_
from odoo.exceptions import UserError, ValidationError
from datetime import datetime
import logging

_logger = logging.getLogger(__name__)



class GeneXpertDelivery(models.Model):
    _name = 'genexpert.delivery'
    _description = 'GeneXpert Delivery Note'
    __rec_name = 'GED_reference'
    _inherit = ['mail.thread']


    GED_reference = fields.Char('Reference', required=True, copy=False, readonly=True,
                                default=lambda self: _('New'))
    #arrival_id = fields.Many2one('genexpert.arrival.line', 'Source Arrival', required=True,
                      #           domain="[('state', '=', 'received')]")
    delivery_date_gc = fields.Date('Delivery Date G.C', default=fields.Date.today, required=True)
    delivery_date_ec = fields.Char('Delivery Date E.C', compute='_compute_ethiopian_date', store=True)
    supplier_id = fields.Many2one('res.partner', string='Delivered To', domain=[('supplier_rank', '>', 0)])
    recipient = fields.Char('Recipient')
    #department = fields.Char('Department')
    #location = fields.Char('Location')
    #delivered_by = fields.Char('Delivered By')
    #received_by = fields.Char('Received By', required=True)
    notes = fields.Text('Delivery Notes')
    genexpert_delivery_line_ids = fields.One2many('genexpert.delivery.line', 'genexpert_delivery_id', string='line')
    #arrival_line_id = fields.Many2one(
     #   'genexpert.arrival.line',
      #  string='Source Arrival Line',
       # domain="[('state', '=', 'received'), ('remaining_qty', '>', 0)]"
    #)

    # Status
    state = fields.Selection([
        ('draft', 'Draft'),
        ('delivered', 'Delivered'),
        ('canceled', 'Canceled'),
    ], string='Status', default='draft', tracking=True)

    @api.model
    def create(self, vals):
        if vals.get('GED_reference', _('New')) == _('New'):
            vals['GED_reference'] = self.env['ir.sequence'].next_by_code('genexpert.delivery.seq') or _('New')
        # record = super().create(vals)
        return super().create(vals)

    @api.onchange('arrival_line_id')
    def _onchange_arrival_line_id(self):
        """Auto-fill product and unit price when arrival line is selected"""
        if self.arrival_line_id:
            self.product_id = self.arrival_line_id.product_id
            self.unit_price = self.arrival_line_id.unit_price

    @api.depends('delivery_date_gc')
    def _compute_ethiopian_date(self):
        """Convert Gregorian date to Ethiopian date"""
        for record in self:
            if record.delivery_date_gc:
                try:
                    gc_date = record.delivery_date_gc
                    eth_date = self._convert_to_ethiopian(gc_date)
                    record.delivery_date_ec = eth_date
                except Exception as e:
                    _logger.error("Ethiopian date conversion error: %s", e)
                    record.delivery_date_ec = "Conversion Error"
            else:
                record.delivery_date_ec = False

    def _convert_to_ethiopian(self, gc_date):
        """Basic Ethiopian date conversion"""
        year = gc_date.year - 8
        return f"{gc_date.day}/{gc_date.month}/{year}"

    #@api.constrains('quantity', 'arrival_line_id')
    #def _check_delivery_quantity(self):
      #  for record in self:
       #     if record.arrival_line_id and record.quantity > record.arrival_line_id.remaining_qty:
        #        raise ValidationError(
         #           f"Delivery quantity ({record.quantity}) exceeds available stock! "
          #          f"Available: {record.arrival_line_id.remaining_qty}"
           #     )

    @api.constrains('quantity', 'arrival_line_id')
    def _check_delivery_quantity(self):
        """Validate delivery quantity against specific arrival line stock - PER ARRIVAL LINE"""
        for record in self:
            if record.arrival_line_id and record.quantity > 0:
                # Get the specific arrival line
                arrival_line = record.arrival_line_id

                # Ensure arrival line is received (has stock)
                if arrival_line.state != 'received':
                    raise ValidationError(
                        f"Cannot deliver from arrival line {arrival_line.id} because it's not in 'received' state!"
                    )

                # Calculate available quantity for THIS specific arrival line
                # Remaining quantity = arrival quantity - all delivered quantities from this arrival line
                delivered_qty = sum(
                    arrival_line.delivery_line_ids.filtered(
                        lambda dl: dl.state == 'delivered' and dl.id != record.id
                    ).mapped('quantity')
                )
                available_qty = arrival_line.quantity - delivered_qty

                # For draft deliveries, also consider other draft deliveries from the same arrival line
                if record.state == 'draft':
                    other_draft_qty = sum(
                        arrival_line.delivery_line_ids.filtered(
                            lambda dl: dl.state == 'draft' and dl.id != record.id
                        ).mapped('quantity')
                    )
                    available_qty = available_qty - other_draft_qty

                # Validate
                if record.quantity > available_qty:
                    raise ValidationError(
                        f"Delivery quantity ({record.quantity}) exceeds available stock from arrival line {arrival_line.id}! "
                        f"Available from this batch: {available_qty}\n"
                        f"Arrival Line Details: Quantity={arrival_line.quantity}, Already Delivered={delivered_qty}"
                    )

    @api.depends('quantity', 'delivery_line_ids.quantity', 'delivery_line_ids.state')
    def _compute_remaining_qty(self):
        """Compute remaining quantity for THIS specific arrival line"""
        for record in self:
            if record.state == 'received':
                # Calculate total delivered quantity from THIS arrival line only
                delivered_qty = sum(
                    record.delivery_line_ids.filtered(
                        lambda line: line.state == 'delivered'
                    ).mapped('quantity')
                )
                record.remaining_qty = record.quantity - delivered_qty
            else:
                record.remaining_qty = 0

    #@api.constrains('quantity')
    #def _check_quantity(self):
     #   for record in self:
      #      if record.quantity <= 0:
       #         raise ValidationError("Delivery quantity must be positive!")
        #    if record.quantity > record.arrival_id.remaining_qty:
         #       raise ValidationError(
          #          f"Delivery quantity exceeds available stock! Available: {record.arrival_id.remaining_qty}")

    

    #def action_confirm_delivery(self):
     #   """Confirm delivery"""
      #  for record in self:
       #     if record.state == 'draft':
          #     record.state = 'delivered'
           #     # Trigger stock computation for all products in this delivery
            #    products = record.genexpert_delivery_line_ids.mapped('product_id')
              #  products._compute_on_hand_qty()
               # # Update arrival line remaining quantities
                #for line in record.genexpert_delivery_line_ids:
                 #   if line.arrival_line_id:
                  #      line.arrival_line_id._compute_remaining_qty()
               # # Log activity
                #record.message_post(body=f"Delivery confirmed to {record.recipient}")
                # Log activity
               # record.message_post(body=f"Delivery confirmed to {record.recipient}. Quantity: {record.quantity}")
    #def action_confirm_delivery(self):
     #   """Confirm arrival and update stock"""
      #  for record in self:
       #     if record.state == 'draft':
        #        record.state = 'delivered'

                # Update all line states
          #      if record.genexpert_delivery_line_ids:
           #         record.genexpert_delivery_line_ids.write({'state': 'delivered'})

                    # Trigger stock computation for all products in this arrival
                   # products = record.genexpert_delivery_line_ids.mapped('product_id')
                    #if products:
                     #   # Update product stock quantities
                      #  products._compute_stock_quantities()

                        # Also update the stock view
                       # try:
                        #    self.env['genexpert.stock'].refresh_advanced_view()
                        #except Exception:
                         #   pass  # Silently fail if stock view not ready

                    # Update delivery line remaining quantities
                    #for line in record.genexpert_delivery_line_ids:
                     #   line._compute_remaining_qty()
                # Log activity
                #record.message_post(body=f"Delivery confirmed with {len(record.genexpert_delivery_line_ids)} line items")
       # return True

    def action_confirm_delivery(self):
        """Confirm delivery and update stock"""
        for record in self:
            if record.state == 'draft':
                # Validate quantities before confirming
                #for line in record.genexpert_delivery_line_ids:
                 #   if line.quantity > line.arrival_line_id.remaining_qty:
                  #      raise UserError(
                   #         f"Delivery quantity ({line.quantity}) exceeds available quantity "
                    #        f"({line.arrival_line_id.remaining_qty}) for product {line.product_id.name}"
                     #   )
                # Validate each line against its specific arrival line
                for line in record.genexpert_delivery_line_ids:
                    if not line.arrival_line_id:
                        raise UserError("All delivery lines must have a source arrival line!")

                    # Use the validation from the constraint method
                    line._check_delivery_quantity()

                record.state = 'delivered'

                # Update all line states
                record.genexpert_delivery_line_ids.write({'state': 'delivered'})

                # Update arrival line remaining quantities
                # Call the method on arrival lines, not delivery lines
                arrival_lines = record.genexpert_delivery_line_ids.mapped('arrival_line_id')
                for arrival_line in arrival_lines:
                    arrival_line._compute_remaining_qty()

                # Update product stock quantities
                products = record.genexpert_delivery_line_ids.mapped('product_id')
                if products:
                    # Invalidate cache to force recomputation
                    products.invalidate_recordset([
                        'on_hand_qty',
                        'reserved_qty',
                        'available_qty',
                        'stock_status'
                    ])

                # Refresh stock view
                try:
                    self.env['genexpert.stock'].refresh_stock_data()
                except Exception as e:
                    _logger.warning("Could not refresh stock view: %s", e)

                # Log activity
                record.message_post(
                    body=f"Delivery confirmed with {len(record.genexpert_delivery_line_ids)} line items"
                )
        return True
    
    def action_cancel(self):
        """Cancel arrival and update stock"""
        for record in self:
            if record.state == 'delivered':
                record.state = 'canceled'
                record.genexpert_delivery_line_ids.write({'state': 'canceled'})

                # Update stock quantities
                products = record.genexpert_delivery_line_ids.mapped('product_id')
                if products:
                    products._compute_stock_quantities()
                    try:
                        self.env['genexpert.stock'].refresh_advanced_view()
                    except Exception as e:
                        _logger.warning("Could not refresh stock view: %s", e)

                record.message_post(body="Delivery canceled")
        return True


    #def action_cancel(self):
     #   self.write({'state': 'canceled'})
   # def action_cancel(self):
    #    """Cancel delivery and revert stock"""
     #   for record in self:
      #      if record.state == 'delivered':
       #         record.state = 'canceled'
        #        # Trigger stock computation for all products in this delivery
         #       products = record.genexpert_delivery_line_ids.mapped('product_id')
          #      products._compute_on_hand_qty()
           #     # Update arrival line remaining quantities
           #     for line in record.genexpert_delivery_line_ids:
            #        if line.arrival_line_id:
             #           line.arrival_line_id._compute_remaining_qty()

    #def action_reset_draft(self):
     #   self.write({'state': 'draft'})
    def action_reset_draft(self):
        """Reset to draft"""
        for record in self:
            if record.state == 'canceled':
                record.state = 'draft'
        
class GenexpertDeliverylLine(models.Model):
    _name = 'genexpert.delivery.line'
    _description = 'Genexpert Delivery Note Line'

    product_id = fields.Many2one('genexpert.product', 'Product', store=True)
    description = fields.Char(string='Description')
    model_no = fields.Char(string='Model No', related='product_id.model_no')
    quantity = fields.Integer('Quantity', required=True)
    unit_price = fields.Float(string='Unit Price' ,related='product_id.standard_price')
    genexpert_delivery_id = fields.Many2one('genexpert.delivery', string='Checklist')
    currency_id = fields.Many2one('res.currency', string='Currency', default=lambda self: self.env.company.currency_id)
    total_price = fields.Monetary(string='Total Price', currency_field='currency_id', compute='_compute_total_price',
                                  store=True)
    #delivery_line_ids = fields.One2many('genexpert.delivery.line', 'arrival_line_id', string='Delivery Lines')
    arrival_line_id = fields.Many2one(
       'genexpert.arrival.line',
      string='Source Arrival Line'
     #domain="[('state', '=', 'received')]"
     )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('delivered', 'Delivered'),
        ('canceled', 'Canceled'),
    ], string='Status', default='draft', tracking=True)
    #remaining_qty = fields.Float(
     #   'Remaining Quantity',
      #  compute='_compute_remaining_qty',
       # store=True,  # Add this to store the field in database
       # readonly=True
    #)

    @api.depends('delivery_date_gc')
    def _compute_ethiopian_date(self):
        """Convert Gregorian date to Ethiopian date"""
        for record in self:
            if record.delivery_date_gc:
                try:
                    # Simple Ethiopian date conversion (basic implementation)
                    # For production, usfe a proper Ethiopian date library
                    gc_date = record.delivery_date_gc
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

    @api.depends('quantity', 'unit_price')
    def _compute_total_price(self):
        for record in self:
            record.total_price = record.quantity * record.unit_price

    @api.onchange('arrival_line_id')
    def _onchange_arrival_line_id(self):
        """Auto-fill product and unit price when arrival line is selected"""
        if self.arrival_line_id:
            self.product_id = self.arrival_line_id.product_id
            self.unit_price = self.arrival_line_id.unit_price

    @api.constrains('quantity', 'arrival_line_id')
    def _check_delivery_quantity(self):
        for record in self:
            if record.arrival_line_id and record.quantity > record.arrival_line_id.remaining_qty:
                raise ValidationError(
                    f"Delivery quantity ({record.quantity}) exceeds available stock! "
                    f"Available: {record.arrival_line_id.remaining_qty}"
                )
            
            
    
            

    
