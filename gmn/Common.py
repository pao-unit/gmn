# Python distribution modules
from enum import Enum

# Community modules
from networkx import ( spring_layout, circular_layout, kamada_kawai_layout,
                       shell_layout, spectral_layout, arf_layout,
                       spiral_layout, forceatlas2_layout )

#-----------------------------------------------------------
#-----------------------------------------------------------
class FunctionType( Enum ):
    '''Enumeration for Function types in Node'''
    Simplex     = 1
    kedmSimplex = 2
    SMap        = 3
    kedmSMap    = 4
    Linear      = 5
    SVR         = 6
    knn         = 7

# GenerateFixedHorizon scoring ------------------------------------
# Default lib is this fraction of the data rows ( pred is the rest )
LIB_FRACTION         = 0.8
# Guards floor( LIB_FRACTION * N ) against floating point error when the
# product is a whole number ( e.g. 0.8 * 5 = 3.9999999999999996 )
LIB_FRACTION_EPSILON = 1E-9
# Every horizon must be scored on at least this many target rows
MIN_SCORED_TARGETS   = 20

# Numerical limits ------------------------------------------------
# A generated or forecast value above this magnitude is divergence
DIVERGENCE_LIMIT     = 1E15

# CompareNetworks text report layout ------------------------------
# Width ( characters ) of the node name column
REPORT_NODE_WIDTH    = 10
# Width ( characters ) of the scored target count column
REPORT_COUNT_WIDTH   = 6

# Plot style, GenerateFixedHorizon plots --------------------------
# Line width of the observed and predicted series
PLOT_LINEWIDTH       = 2
# Font size of subplot titles, labels and ticks
PLOT_FONTSIZE        = 12
# Font size of the legend in each subplot
PLOT_LEGEND_FONTSIZE = 11

# Plot sizes and limits -------------------------------------------
# Figure size ( inches ) of the predictions plot
PLOT_PREDICTIONS_SIZE = ( 8, 8 )
# Figure size ( inches ) of the metrics plot, before the mapping strip
PLOT_METRICS_SIZE     = ( 8, 5 )
# CompareNetworks : default maximum networks in prediction / graph plots
PLOT_LIMIT            = 12
# Metrics plot : wrap width ( characters ) of the short name mapping strip
MAP_WRAP_WIDTH        = 70

# Network graph plot ----------------------------------------------
# Supported networkx layouts, by command line name
GRAPH_LAYOUTS = { 'spring'       : spring_layout,
                  'circular'     : circular_layout,
                  'kamada_kawai' : kamada_kawai_layout,
                  'shell'        : shell_layout,
                  'spectral'     : spectral_layout,
                  'arf'          : arf_layout,
                  'spiral'       : spiral_layout,
                  'forceatlas2'  : forceatlas2_layout }
# Seed for the stochastic layouts ( repeatable figures )
GRAPH_LAYOUT_SEED      = 1
# Union node count above which each network gets its own layout instead
# of one layout shared by all panels
GRAPH_SHARED_MAX_NODES = 500
# Panel columns in the graph figure
GRAPH_COLUMNS          = 3
# Panel size ( inches ) : the figure size follows the panel grid
GRAPH_PANEL_WIDTH      = 4
GRAPH_PANEL_HEIGHT     = 4.5
# Drawing defaults : node marker size, node and target node color,
# arrow head size and edge line width
GRAPH_NODE_SIZE        = 30
GRAPH_NODE_COLOR       = '#1f78b4'
GRAPH_TARGET_COLOR     = 'red'
GRAPH_ARROW_SIZE       = 10
GRAPH_EDGE_WIDTH       = 1.2
