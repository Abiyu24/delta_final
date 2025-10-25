from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class GeneXpertStock(models.Model):
    _name = 'genexpert.stock'
    _description = 'GeneXpert Stock Level'
    _auto = False  # This will be a SQL view
    _rec_name = 'product_id'

    product_id = fields.Many2one('genexpert.product', 'Product', readonly=True)
    product_code = fields.Char('Product Code', readonly=True)
    model_no = fields.Char('Model Number', readonly=True)
    product_category = fields.Selection([
        ('cartridge', 'Test Cartridge'),
        ('reagent', 'Reagent'),
        ('machine', 'Machine/Equipment'),
        ('accessory', 'Accessory'),
        ('consumable', 'Consumable'),
    ], string='Product Category', readonly=True)

    # REMOVE store=True for SQL view models - they are computed on the fly
    total_arrivals = fields.Integer('Total Arrived', readonly=True)
    total_deliveries = fields.Integer('Total Delivered', readonly=True)
    current_stock = fields.Integer('Current Stock', readonly=True)
    reserved_qty = fields.Integer('Reserved Quantity', readonly=True)
    available_qty = fields.Integer('Available Quantity', readonly=True)
    stock_status = fields.Selection([
        ('in_stock', 'In Stock'),
        ('low_stock', 'Low Stock'),
        ('out_of_stock', 'Out of Stock'),
        ('over_stock', 'Over Stock'),
    ], string='Stock Status', readonly=True)

    def init(self):
        """Create the SQL view for stock levels - FIXED VERSION"""
        try:
            self._create_working_view()
            _logger.info("GeneXpert stock view created successfully")
        except Exception as e:
            _logger.error("Error creating genexpert_stock view: %s", e)
            self._create_basic_view()

    def _create_working_view(self):
        """Create SQL view that understands per-arrival-line tracking"""
        self._cr.execute("DROP VIEW IF EXISTS genexpert_stock")
        self._cr.execute("""
            CREATE OR REPLACE VIEW genexpert_stock AS
            SELECT 
                row_number() OVER () as id,
                p.id as product_id,
                p.product_code as product_code,
                p.model_no as model_no,
                p.product_category as product_category,

                -- Total arrivals (sum of all arrival lines)
                COALESCE((
                    SELECT SUM(quantity) 
                    FROM genexpert_arrival_line al 
                    WHERE al.product_id = p.id AND al.state = 'received'
                ), 0) as total_arrivals,

                -- Total deliveries (sum of all delivery lines)
                COALESCE((
                    SELECT SUM(quantity) 
                    FROM genexpert_delivery_line dl 
                    WHERE dl.product_id = p.id AND dl.state = 'delivered'
                ), 0) as total_deliveries,

                -- Current stock (total arrivals - total deliveries)
                COALESCE((
                    SELECT SUM(quantity) 
                    FROM genexpert_arrival_line al 
                    WHERE al.product_id = p.id AND al.state = 'received'
                ), 0) - COALESCE((
                    SELECT SUM(quantity) 
                    FROM genexpert_delivery_line dl 
                    WHERE dl.product_id = p.id AND dl.state = 'delivered'
                ), 0) as current_stock,

                -- Reserved quantity (draft deliveries)
                COALESCE((
                    SELECT SUM(quantity) 
                    FROM genexpert_delivery_line dl 
                    WHERE dl.product_id = p.id AND dl.state = 'draft'
                ), 0) as reserved_qty,

                -- Available quantity
                (COALESCE((
                    SELECT SUM(quantity) 
                    FROM genexpert_arrival_line al 
                    WHERE al.product_id = p.id AND al.state = 'received'
                ), 0) - COALESCE((
                    SELECT SUM(quantity) 
                    FROM genexpert_delivery_line dl 
                    WHERE dl.product_id = p.id AND dl.state = 'delivered'
                ), 0) - COALESCE((
                    SELECT SUM(quantity) 
                    FROM genexpert_delivery_line dl 
                    WHERE dl.product_id = p.id AND dl.state = 'draft'
                ), 0)) as available_qty,

                -- Stock status
                CASE 
                    WHEN (COALESCE((
                        SELECT SUM(quantity) 
                        FROM genexpert_arrival_line al 
                        WHERE al.product_id = p.id AND al.state = 'received'
                    ), 0) - COALESCE((
                        SELECT SUM(quantity) 
                        FROM genexpert_delivery_line dl 
                        WHERE dl.product_id = p.id AND dl.state = 'delivered'
                    ), 0)) <= 0 
                    THEN 'out_of_stock'
                    WHEN p.min_stock_level > 0 AND 
                         (COALESCE((
                            SELECT SUM(quantity) 
                            FROM genexpert_arrival_line al 
                            WHERE al.product_id = p.id AND al.state = 'received'
                         ), 0) - COALESCE((
                            SELECT SUM(quantity) 
                            FROM genexpert_delivery_line dl 
                            WHERE dl.product_id = p.id AND dl.state = 'delivered'
                         ), 0)) <= p.min_stock_level
                    THEN 'low_stock'
                    WHEN p.max_stock_level > 0 AND 
                         (COALESCE((
                            SELECT SUM(quantity) 
                            FROM genexpert_arrival_line al 
                            WHERE al.product_id = p.id AND al.state = 'received'
                         ), 0) - COALESCE((
                            SELECT SUM(quantity) 
                            FROM genexpert_delivery_line dl 
                            WHERE dl.product_id = p.id AND dl.state = 'delivered'
                         ), 0)) > p.max_stock_level
                    THEN 'over_stock'
                    ELSE 'in_stock'
                END as stock_status

            FROM genexpert_product p
            WHERE p.active = true
        """)

    #def _create_working_view(self):
     #   """Create a working SQL view that calculates all values"""
      #  self._cr.execute("DROP VIEW IF EXISTS genexpert_stock")
       # self._cr.execute("""
        #    CREATE OR REPLACE VIEW genexpert_stock AS
         #   SELECT 
          #      row_number() OVER () as id,
           #     p.id as product_id,
            #    p.product_code as product_code,
             #   p.model_no as model_no,
              #  p.product_category as product_category,

             #   -- Calculate total arrivals
              #  COALESCE((
               #     SELECT SUM(quantity) 
                #    FROM genexpert_arrival_line al 
                 #   WHERE al.product_id = p.id AND al.state = 'received'
               # ), 0) as total_arrivals,

                #-- Calculate total deliveries
                #COALESCE((
                 #   SELECT SUM(quantity) 
                  #  FROM genexpert_delivery_line dl 
                  #  WHERE dl.product_id = p.id AND dl.state = 'delivered'
                #), 0) as total_deliveries,

               # -- Calculate current stock
               # COALESCE((
                #    SELECT SUM(quantity) 
                 #   FROM genexpert_arrival_line al 
                  #  WHERE al.product_id = p.id AND al.state = 'received'
                #), 0) - COALESCE((
                 #   SELECT SUM(quantity) 
                  #  FROM genexpert_delivery_line dl 
                  #  WHERE dl.product_id = p.id AND dl.state = 'delivered'
                #), 0) as current_stock,

                #-- Calculate reserved quantity
                #COALESCE((
                 #   SELECT SUM(quantity) 
                 #   FROM genexpert_delivery_line dl 
                 #   WHERE dl.product_id = p.id AND dl.state = 'draft'
                #), 0) as reserved_qty,

              #  -- Calculate available quantity
               # (COALESCE((
                #    SELECT SUM(quantity) 
                 #   FROM genexpert_arrival_line al 
                  #  WHERE al.product_id = p.id AND al.state = 'received'
               # ), 0) - COALESCE((
                #    SELECT SUM(quantity) 
                 #   FROM genexpert_delivery_line dl 
                  #  WHERE dl.product_id = p.id AND dl.state = 'delivered'
               # ), 0) - COALESCE((
                #    SELECT SUM(quantity) 
                 #   FROM genexpert_delivery_line dl 
                  #  WHERE dl.product_id = p.id AND dl.state = 'draft'
                #), 0)) as available_qty,

               # -- Calculate stock status
                #CASE 
                 #   WHEN (COALESCE((
                  #      SELECT SUM(quantity) 
                   #     FROM genexpert_arrival_line al 
                    #    WHERE al.product_id = p.id AND al.state = 'received'
                   # ), 0) - COALESCE((
                    #    SELECT SUM(quantity) 
                     #   FROM genexpert_delivery_line dl 
                   #     WHERE dl.product_id = p.id AND dl.state = 'delivered'
                   # ), 0)) <= 0 
                  #  THEN 'out_of_stock'
                  #  WHEN p.min_stock_level > 0 AND 
                   #      (COALESCE((
                    #        SELECT SUM(quantity) 
                    #        FROM genexpert_arrival_line al 
                    #        WHERE al.product_id = p.id AND al.state = 'received'
                    #     ), 0) - COALESCE((
                    #        SELECT SUM(quantity) 
                    #        FROM genexpert_delivery_line dl 
                    #        WHERE dl.product_id = p.id AND dl.state = 'delivered'
                    #     ), 0)) <= p.min_stock_level
                    #THEN 'low_stock'
                    #WHEN p.max_stock_level > 0 AND 
                     #    (COALESCE((
                      #      SELECT SUM(quantity) 
                       #     FROM genexpert_arrival_line al 
                        #    WHERE al.product_id = p.id AND al.state = 'received'
                        # ), 0) - COALESCE((
                         #   SELECT SUM(quantity) 
                         #   FROM genexpert_delivery_line dl 
                         #   WHERE dl.product_id = p.id AND dl.state = 'delivered'
                        # ), 0)) > p.max_stock_level
                   # THEN 'over_stock'
                   # ELSE 'in_stock'
                #END as stock_status

           # FROM genexpert_product p
           # WHERE p.active = true
        #""")

    def _create_basic_view(self):
        """Create the most basic view as fallback"""
        try:
            self._cr.execute("DROP VIEW IF EXISTS genexpert_stock")
            self._cr.execute("""
                CREATE OR REPLACE VIEW genexpert_stock AS
                SELECT 
                    row_number() OVER () as id,
                    p.id as product_id,
                    p.product_code as product_code,
                    p.model_no as model_no,
                    p.product_category as product_category,
                    0 as total_arrivals,
                    0 as total_deliveries,
                    0 as current_stock,
                    0 as reserved_qty,
                    0 as available_qty,
                    'out_of_stock' as stock_status
                FROM genexpert_product p
                WHERE p.active = true
            """)
        except Exception as e:
            _logger.error("Error creating basic genexpert_stock view: %s", e)

    # REMOVE the _compute_stock_fields method - values are now calculated in SQL
    # The SQL view already provides all the calculated values

    def refresh_stock_data(self):
        """Method to manually refresh stock view"""
        try:
            self._create_working_view()
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Success',
                    'message': 'Stock data refreshed successfully',
                    'type': 'success',
                    'sticky': False,
                }
            }
        except Exception as e:
            _logger.error("Error refreshing stock view: %s", e)
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Error',
                    'message': f'Failed to refresh stock view: {str(e)}',
                    'type': 'danger',
                    'sticky': False,
                }
            }

    def action_view_product(self):
        """Open the product form from stock view"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'genexpert.product',
            'res_id': self.product_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_view_arrivals(self):
        """View all arrivals for this product"""
        self.ensure_one()
        return {
            'name': f'Arrivals - {self.product_id.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'genexpert.arrival.line',
            'view_mode': 'tree,form',
            'domain': [('product_id', '=', self.product_id.id), ('state', '=', 'received')],
            'context': {'search_default_group_by_product': 1}
        }

    def action_view_deliveries(self):
        """View all deliveries for this product"""
        self.ensure_one()
        return {
            'name': f'Deliveries - {self.product_id.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'genexpert.delivery.line',
            'view_mode': 'tree,form',
            'domain': [('product_id', '=', self.product_id.id)],
            'context': {'search_default_group_by_state': 1}
        }