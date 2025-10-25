from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime
import logging
from odoo.tools import image_process

_logger = logging.getLogger(__name__)


class GeneXpertProduct(models.Model):
    _name = 'genexpert.product'
    _description = 'GeneXpert Products (Non-Accounting)'
    _inherit = ['mail.thread']
    _order = 'name asc'

    name = fields.Char('Product Description', required=True)
    product_code = fields.Char('Product Code', required=True)
    model_no = fields.Char('Model Number')
    standard_price = fields.Float('Unit Price', default=0.0)
    notes = fields.Text('Notes')
    active = fields.Boolean('Active', default=True)


    uom_id = fields.Many2one('uom.uom', 'Unit of Measure', required=True,
                             help="Default unit of measure used for all stock operations.")
    can_image_1024_be_zoomed = fields.Boolean("Can Image 1024 be zoomed", compute='_compute_can_image_1024_be_zoomed',
                                              store=True)

    # Stock tracking fields
    on_hand_qty = fields.Integer('On Hand Quantity', compute='_compute_stock_quantities', store=True)
    reserved_qty = fields.Integer('Reserved Quantity', compute='_compute_stock_quantities', store=True)
    available_qty = fields.Integer('Available Quantity', compute='_compute_stock_quantities', store=True)

    # Product categorization
    product_category = fields.Selection([
        ('cartridge', 'Test Cartridge'),
        ('reagent', 'Reagent'),
        ('machine', 'Machine/Equipment'),
        ('accessory', 'Accessory'),
        ('consumable', 'Consumable'),
    ], string='Product Category', required=True, default='cartridge')

    # Expiry tracking
    has_expiry = fields.Boolean('Has Expiry Date')
    shelf_life_days = fields.Integer('Shelf Life (Days)', help="Number of days until expiry after receipt")

    # Minimum stock level alerts
    min_stock_level = fields.Integer('Minimum Stock Level', help="Alert when stock falls below this level")
    max_stock_level = fields.Integer('Maximum Stock Level', help="Target maximum stock level")

    # Storage requirements
    storage_temp = fields.Selection([
        ('room_temp', 'Room Temperature (15-30°C)'),
        ('refrigerated', 'Refrigerated (2-8°C)'),
        ('frozen', 'Frozen (-20°C)'),
        ('ultra_cold', 'Ultra Cold (-70°C)'),
    ], string='Storage Temperature', default='room_temp')

    # Status tracking
    stock_status = fields.Selection([
        ('in_stock', 'In Stock'),
        ('low_stock', 'Low Stock'),
        ('out_of_stock', 'Out of Stock'),
        ('over_stock', 'Over Stock'),
    ], string='Stock Status', compute='_compute_stock_status', store=True)

    # Image fields
    image_1920 = fields.Image("Image", max_width=1920, max_height=1920)
    image_1024 = fields.Image("Image 1024", related='image_1920', max_width=1024, max_height=1024, store=True)

    _sql_constraints = [
        ('product_code_uniq', 'unique(product_code)', 'Product code must be unique!'),
        ('positive_min_stock', 'CHECK(min_stock_level >= 0)', 'Minimum stock level cannot be negative!'),
        ('positive_max_stock', 'CHECK(max_stock_level >= 0)', 'Maximum stock level cannot be negative!'),
        ('valid_shelf_life', 'CHECK(shelf_life_days >= 0)', 'Shelf life cannot be negative!'),
    ]

    @api.depends('image_1920', 'image_1024')
    def _compute_can_image_1024_be_zoomed(self):
        for product in self:
            if product.image_1920 and product.image_1024:
                # Check if original image is larger than the 1024 version
                product.can_image_1024_be_zoomed = len(product.image_1920) > len(product.image_1024)
            else:
                product.can_image_1024_be_zoomed = False

    @api.depends('on_hand_qty', 'min_stock_level', 'max_stock_level')
    def _compute_stock_status(self):
        for product in self:
            if product.on_hand_qty <= 0:
                product.stock_status = 'out_of_stock'
            elif product.on_hand_qty <= product.min_stock_level:
                product.stock_status = 'low_stock'
            elif product.on_hand_qty > product.max_stock_level > 0:
                product.stock_status = 'over_stock'
            else:
                product.stock_status = 'in_stock'

    @api.depends_context('company')
    def _compute_stock_quantities(self):
        """Compute on-hand, reserved, and available quantities from arrivals and deliveries"""
        if not self:
            return

        # REMOVED: All stock view dependencies - they're causing transaction issues

        # Use read_group for efficient aggregation
        arrival_data = self.env['genexpert.arrival.line'].read_group(
            domain=[('product_id', 'in', self.ids), ('state', '=', 'received')],
            fields=['product_id', 'quantity:sum'],
            groupby=['product_id']
        )
        arrival_dict = {data['product_id'][0]: data['quantity'] for data in arrival_data}

        delivery_data = self.env['genexpert.delivery.line'].read_group(
            domain=[('product_id', 'in', self.ids), ('state', '=', 'delivered')],
            fields=['product_id', 'quantity:sum'],
            groupby=['product_id']
        )
        delivery_dict = {data['product_id'][0]: data['quantity'] for data in delivery_data}

        reserved_data = self.env['genexpert.delivery.line'].read_group(
            domain=[('product_id', 'in', self.ids), ('state', '=', 'draft')],
            fields=['product_id', 'quantity:sum'],
            groupby=['product_id']
        )
        reserved_dict = {data['product_id'][0]: data['quantity'] for data in reserved_data}

        for product in self:
            total_arrivals = arrival_dict.get(product.id, 0)
            total_deliveries = delivery_dict.get(product.id, 0)
            total_reserved = reserved_dict.get(product.id, 0)

            product.on_hand_qty = total_arrivals - total_deliveries
            product.reserved_qty = total_reserved
            product.available_qty = product.on_hand_qty - product.reserved_qty

    #@api.depends_context('company')
    #def _compute_stock_quantities(self):
     #   """Compute on-hand, reserved, and available quantities from arrivals and deliveries"""
        # First try to use the stock view for better performance
      #  Stock = self.env['genexpert.stock']

        # Refresh the stock view to ensure latest data
       # try:
        #    if hasattr(Stock, 'refresh_advanced_view'):
         #       Stock.refresh_advanced_view()
       # except Exception:
            # If stock view fails, fall back to direct computation
        #    pass

        # Try to get data from stock view first (more efficient)
       # stock_records = Stock.search([('product_id', 'in', self.ids)])
       # stock_dict = {record.product_id.id: record for record in stock_records}

       # for product in self:
        #    if product.id in stock_dict:
         #       # Use stock view data
          #      stock_record = stock_dict[product.id]
           #     product.on_hand_qty = stock_record.current_stock
            #    product.reserved_qty = stock_record.reserved_qty
             #   product.available_qty = stock_record.available_qty
             #   product.stock_status = stock_record.stock_status
            #else:
                # Fallback: Compute directly from arrival and delivery lines
             #   arrival_lines = self.env['genexpert.arrival.line'].search([
              #      ('product_id', '=', product.id),
               #     ('state', '=', 'received')
               # ])
                #total_arrivals = sum(arrival_lines.mapped('quantity'))

             #   delivery_lines = self.env['genexpert.delivery.line'].search([
              #      ('product_id', '=', product.id),
               #     ('state', '=', 'delivered')
                #])
               # total_deliveries = sum(delivery_lines.mapped('quantity'))

              #  reserved_deliveries = self.env['genexpert.delivery.line'].search([
               #     ('product_id', '=', product.id),
                #    ('state', '=', 'draft')
                #])
                #total_reserved = sum(reserved_deliveries.mapped('quantity'))

               # product.on_hand_qty = total_arrivals - total_deliveries
               # product.reserved_qty = total_reserved
               # product.available_qty = product.on_hand_qty - product.reserved_qty

                # Compute stock status
               # if product.on_hand_qty <= 0:
                 #   product.stock_status = 'out_of_stock'
                #elif product.min_stock_level and product.on_hand_qty <= product.min_stock_level:
                 #   product.stock_status = 'low_stock'
                ##elif product.max_stock_level and product.on_hand_qty > product.max_stock_level:
                 #   product.stock_status = 'over_stock'
                #else:
                #    product.stock_status = 'in_stock'

    # Validation Methods
    @api.constrains('product_code')
    def _check_product_code_format(self):
        """Validate product code format"""
        for product in self:
            if product.product_code:
                # Ensure product code is alphanumeric and between 3-20 characters
                if not product.product_code.replace('_', '').isalnum():
                    raise ValidationError(_(
                        "Product code must contain only letters, numbers, and underscores. "
                        "Invalid code: %s") % product.product_code)
                if len(product.product_code) < 3 or len(product.product_code) > 20:
                    raise ValidationError(_(
                        "Product code must be between 3 and 20 characters long. "
                        "Current length: %s") % len(product.product_code))

    @api.constrains('min_stock_level', 'max_stock_level')
    def _check_stock_levels(self):
        """Validate that min stock level is less than max stock level"""
        for product in self:
            if product.min_stock_level > 0 and product.max_stock_level > 0:
                if product.min_stock_level >= product.max_stock_level:
                    raise ValidationError(_(
                        "Minimum stock level (%s) must be less than maximum stock level (%s)!"
                    ) % (product.min_stock_level, product.max_stock_level))

    @api.constrains('shelf_life_days')
    def _check_shelf_life(self):
        """Validate shelf life days"""
        for product in self:
            if product.has_expiry and product.shelf_life_days <= 0:
                raise ValidationError(_(
                    "Shelf life must be positive when product has expiry date!"
                ))

    @api.constrains('standard_price')
    def _check_standard_price(self):
        """Validate standard price for donated items"""
        for product in self:
            if product.standard_price < 0:
                raise ValidationError(_(
                    "Standard price cannot be negative! Use 0 for donated items."
                ))

    # Business Logic Methods
    def action_view_arrivals(self):
        """Action to view all arrivals for this product"""
        self.ensure_one()
        return {
            'name': _('Arrivals for %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'genexpert.arrival.line',
            'view_mode': 'list,form',
            'domain': [('product_id', '=', self.id)],
            'context': {'default_product_id': self.id}
        }

    def action_view_deliveries(self):
        """Action to view all deliveries for this product"""
        self.ensure_one()
        return {
            'name': _('Deliveries for %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'genexpert.delivery.line',
            'view_mode': 'list,form',
            'domain': [('product_id', '=', self.id)],
            'context': {}
        }

    def action_check_stock_alerts(self):
        """Check and return stock alerts for this product"""
        self.ensure_one()
        alerts = []

        if self.stock_status == 'low_stock':
            alerts.append({
                'type': 'warning',
                'message': _('Low stock alert: %s units remaining (min: %s)') % (
                    self.on_hand_qty, self.min_stock_level)
            })
        elif self.stock_status == 'out_of_stock':
            alerts.append({
                'type': 'danger',
                'message': _('Out of stock! Current quantity: 0')
            })
        elif self.stock_status == 'over_stock':
            alerts.append({
                'type': 'info',
                'message': _('Over stock: %s units (max: %s)') % (
                    self.on_hand_qty, self.max_stock_level)
            })

        return alerts

    def get_stock_movement_report(self, days=30):
        """Generate stock movement report for the last N days"""
        self.ensure_one()
        end_date = fields.Date.today()
        start_date = end_date - datetime.timedelta(days=days)

        arrivals = self.env['genexpert.arrival.line'].search([
            ('product_id', '=', self.id),
            ('state', '=', 'received'),
            ('arrival_date_gc', '>=', start_date),
            ('arrival_date_gc', '<=', end_date)
        ])

        deliveries = self.env['genexpert.delivery.line'].search([
            ('product_id', '=', self.id),
            ('state', '=', 'delivered'),
            ('delivery_date_gc', '>=', start_date),
            ('delivery_date_gc', '<=', end_date)
        ])

        return {
            'product': self.name,
            'period': f"{start_date} to {end_date}",
            'total_arrivals': sum(arrivals.mapped('quantity')),
            'total_deliveries': sum(deliveries.mapped('quantity')),
            'arrival_count': len(arrivals),
            'delivery_count': len(deliveries),
            'net_movement': sum(arrivals.mapped('quantity')) - sum(deliveries.mapped('quantity'))
        }

    # Override create method for additional validation
    @api.model
    def create(self, vals):
        # Pre-validation before creation
        if 'product_code' in vals:
            product_code = vals['product_code']
            if self.search([('product_code', '=', product_code)]):
                raise ValidationError(_(
                    "Product with code '%s' already exists! Product code must be unique."
                ) % product_code)

        # Set default UoM if not provided
        if 'uom_id' not in vals:
            default_uom = self.env.ref('uom.product_uom_unit')
            vals['uom_id'] = default_uom.id

        return super().create(vals)

    def write(self, vals):
        # Prevent deactivating products with existing stock
        if 'active' in vals and not vals['active']:
            for product in self:
                if product.on_hand_qty > 0:
                    raise ValidationError(_(
                        "Cannot deactivate product '%s' while it has on-hand quantity (%s units). "
                        "Please consume or adjust the stock first."
                    ) % (product.name, product.on_hand_qty))

        return super().write(vals)

    def unlink(self):
        # Prevent deletion of products with stock movement history
        for product in self:
            arrivals = self.env['genexpert.arrival.line'].search([('product_id', '=', product.id)])
            deliveries = self.env['genexpert.delivery.line'].search([('product_id', '=', product.id)])

            if arrivals or deliveries:
                raise ValidationError(_(
                    "Cannot delete product '%s' because it has stock movement history. "
                    "You can deactivate it instead."
                ) % product.name)

        return super().unlink()