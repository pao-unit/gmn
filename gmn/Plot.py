# Python distribution modules
from   os       import environ # Wayland Gnome warning
from   pathlib  import Path
import textwrap

# supress warning: pyplot does not like wayland (use pyQt)
if "XDG_SESSION_TYPE" in environ:
    if environ["XDG_SESSION_TYPE"] == 'wayland' :
        environ["XDG_SESSION_TYPE"] = "xcb"

# Community modules
import matplotlib.pyplot as plt
from   numpy    import array, arange
from   pandas   import to_datetime, Series
from   networkx import compose_all, draw_networkx, draw_networkx_nodes

# Local modules
from pyEDM import ComputeError
from .Common import ( PLOT_LINEWIDTH, PLOT_FONTSIZE, PLOT_LEGEND_FONTSIZE,
                      GRAPH_SHARED_MAX_NODES, GRAPH_COLUMNS, GRAPH_NODE_SIZE,
                      GRAPH_NODE_COLOR, GRAPH_TARGET_COLOR, GRAPH_ARROW_SIZE,
                      GRAPH_EDGE_WIDTH, GRAPH_PANEL_WIDTH,
                      GRAPH_PANEL_HEIGHT, MAP_WRAP_WIDTH,
                      PLOT_PREDICTIONS_SIZE, PLOT_METRICS_SIZE )
from .Auxiliary import GraphLayout, LongestPathLines

#--------------------------------------------------------------
#--------------------------------------------------------------
def Plot( self ):
    '''Method of class GMN

    Plot either timeseries (time) or time & state-space (state).
    Parameters specify the plot options ( showPlot, plotType, plotColumns,
    plotFile, figureSize ) : from the config file, a command line flag
    overriding it.
    '''

    # Local references for convenience
    parameters = self.Parameters
    data       = self.Network.data
    gmnData    = self.DataOut

    plotTitle = parameters.function + "  "       +\
                parameters.mode                  +\
                "  E="   + str( parameters.E   ) +\
                "  tau=" + str( parameters.tau ) +\
                "  Tp="  + str( parameters.Tp  ) 

    # A copy : invalid columns are removed from it below
    plotColumns = list( parameters.plotColumns )

    if not len( plotColumns ) :
        raise RuntimeError( "GMN.Plot(): No plot columns found." )

    # Check for invalid columns
    invalidColumns = []
    for plotColumn in plotColumns :
        if plotColumn not in gmnData.columns :
            print( "GMN.Plot():", plotColumn, "not in GMN data, ignoring." )
            invalidColumns.append( plotColumn )

        if plotColumn not in data.columns :
            print( "GMN.Plot():", plotColumn, "not in Network data, ignoring." )
            if plotColumn not in invalidColumns :
                invalidColumns.append( plotColumn )

    if invalidColumns :
        for invalidColumn in invalidColumns:
            plotColumns.remove( invalidColumn )

        print( "GMN.Plot(): new plotColumns:", plotColumns )

    # First column [:, 0] is PRESUMED to be time vector
    timeData = data.iloc   [:, 0]
    timeGMN  = gmnData.iloc[:, 0]

    # if time Series are strings try to convert to pandas Timestamp
    if isinstance( timeData[0], str ) :
        try :
            td = to_datetime( timeData )
            timeData = td
        except :
            pass

    if isinstance( timeGMN[0], str ) :
        try :
            tg = to_datetime( timeGMN )
            timeGMN = tg
        except :
            pass

    # If both time Series are still string, convert to integer sequence
    if isinstance( timeData[0], str ) and isinstance( timeGMN[0],  str ):
        # convert to sequental integer
        timeData = array( [ i for i in range( data.shape[0] ) ] )
        timeGMN  = array( [ i for i in range( gmnData.shape[0] ) ] )

    if "generate" in parameters.mode.lower() :
        timeLib = timeData [ range( parameters.predictionStart ) ]
        dataLib = data.iloc[ range( parameters.predictionStart ), : ]

        # range for observed data over library [ 0 : predictionStart ]
        dataPred_i = range( parameters.predictionStart - 1, data.shape[0] )
        # range for GMN predicted in the observed data
        pred_i = range(parameters.predictionStart,
                       parameters.predictionStart + parameters.predictionLength)
    else :
        # Forecast mode
        library_i  = range( 0, data.shape[0] - gmnData.shape[0] + 1 )
        timeLib    = timeData [ library_i ]
        dataLib    = data.iloc[ library_i, : ]

        dataPred_i = range( data.shape[0] - gmnData.shape[0] - 1,
                            data.shape[0] )
        pred_i     = range( data.shape[0] - gmnData.shape[0], data.shape[0] )

    #----------------------------------------------------------------------
    # Time series plots
    #----------------------------------------------------------------------
    if 'time' in parameters.plotType.lower() :
        # plotColumns rows x 2 columns
        fig, ax = plt.subplots( len( plotColumns ), 2 )
        fig.set_size_inches( parameters.figureSize )
        fig.suptitle( plotTitle )
        fig.tight_layout( rect = ( 0, 0, 1, 0.98 ) )

        i = 0
        for col in plotColumns:
            if len( plotColumns ) == 1 : # ax is not 2-D
                axs = ax
            else :
                axs = ax[i]

            dataCol    = data   [ col ].to_numpy()
            gmnDataCol = gmnData[ col ].to_numpy()

            if pred_i[-1] < data.shape[0] :
                err = ComputeError( dataCol[ pred_i ], gmnDataCol )
                rho = round( err[ 'rho' ], 2 )
            else :
                rho = '' # Generated data exceeds observations

            axs[0].plot( timeData, dataCol,        label = col + ' Observed' )
            axs[1].plot( timeLib,  dataLib[ col ], label = col + ' Library'  )
            axs[1].plot( timeGMN,  gmnDataCol,
                         label = col + ' ' + parameters.mode + \
                         " [" + str( rho ) + "]" )
            axs[0].legend( loc = 'upper left', # frameon = False,
                           borderpad = 0.2, borderaxespad = 0.2 )
            axs[1].legend( loc = 'upper left', # frameon = False,
                           borderpad = 0.2, borderaxespad = 0.2 )
            i = i + 1

    #----------------------------------------------------------------------
    # Time series and state-space against first col
    #----------------------------------------------------------------------
    elif 'state' in parameters.plotType.lower() :
        col0        = plotColumns[0]
        dataCol0    = data   [ col0 ].to_numpy()
        gmnDataCol0 = gmnData[ col0 ].to_numpy()

        # plotColumns rows x 2 or 3 columns
        # Column 1 : Lib and generated time series
        # Column 2 : Overlapped lib & generated scatter plot (If overlap)
        # Column 3 : GMN vs. GMN scatterplot
        if len(dataCol0[ dataPred_i ]) < 6 :
            numPlotColumns = 2
        else :
            numPlotColumns = 3

        fig, ax = plt.subplots( len( plotColumns ), numPlotColumns )
        fig.set_size_inches( parameters.figureSize )
        fig.suptitle( plotTitle + '  N=' + str( len( data ) ) + '  ' +\
                      'lib=' + str( parameters.predictionStart ) )
        fig.tight_layout( rect = ( 0, 0, 1, 0.98 ) )

        i_ax = 0
        for col in plotColumns:
            dataCol1    = data   [ col ].to_numpy()
            gmnDataCol1 = gmnData[ col ].to_numpy()

            if pred_i[-1] < data.shape[0] :
                err = ComputeError( dataCol1[pred_i], gmnDataCol1 )
                rho = round( err[ 'rho' ], 2 )
            else :
                rho = '' # Generated data exceeds observations

            if len( plotColumns ) == 1 : # ax is not 2-D
                axs = ax
            else :
                axs = ax[ i_ax ]

            # Timeseries of library + GMN prediction
            axs[0].plot( timeLib, dataLib[col], label = col + ' Lib' )
            axs[0].plot( timeGMN, gmnData[col], label = col + ' GMN' )
            axs[0].legend( loc = 'upper left',
                           borderpad = 0.2, borderaxespad = 0. )

            if numPlotColumns == 3 :
                # Phase-space plot of observed data over the prediction indices
                axs[1].plot( dataCol1[ dataPred_i ], dataCol0[ dataPred_i ],
                             'o', markersize = 2,
                             label = "Lib: " + col0 + " ~ " + col )
                axs[1].plot( dataCol1[-1], dataCol0[-1],
                             '*', markersize = 8, color = 'red' )
                axs[1].legend( loc = 'upper center',
                               handlelength = 0, markerscale = 0,#frameon=False,
                               borderpad = 0.2, borderaxespad = 0.2 )

            if numPlotColumns == 2 :
                axs_X = axs[1]
            else :
                axs_X = axs[2]

            # Phase-space plot of GMN data over the prediction indices
            axs_X.plot( gmnDataCol1, gmnDataCol0, 'o', markersize = 2,
                        label = "GMN: " + col0 + " ~ " + col +\
                                 " [" + str( rho ) + "]",
                        color = 'darkorange')
            axs_X.plot( gmnDataCol1[-1], gmnDataCol0[-1],
                        '*', markersize = 8, color = 'red' )
            axs_X.legend( loc = 'upper center',
                          handlelength = 0, markerscale = 0, #frameon = False,
                          borderpad = 0.2, borderaxespad = 0.2 )

            i_ax = i_ax + 1


    # Save figure file if requested : in outPath ( an absolute plotFile is
    # used as is )
    if len( parameters.plotFile ) :
        plotFile = str( Path( parameters.outPath ) / parameters.plotFile )
        plt.savefig( plotFile,
                     dpi = None, facecolor = 'w', edgecolor = 'w',
                     orientation = 'portrait', format = None,
                     transparent = False, bbox_inches = None,
                     pad_inches = 0.1, metadata = None )

    # Show pop-up if requested, user must destroy via GUI
    if parameters.showPlot :
        plt.show()

    if len( parameters.plotFile ) :
        plt.close( fig )

#--------------------------------------------------------------
#--------------------------------------------------------------
def _TimeAxis( timeData ):
    '''Time column as a plottable Series, same conversion as Plot() :
       strings to Timestamp, else an integer sequence.'''

    if isinstance( timeData.iloc[ 0 ], str ) :
        try :
            return to_datetime( timeData )
        except Exception :
            return Series( arange( len( timeData ) ), index = timeData.index )

    return timeData

#--------------------------------------------------------------
def _Finish( fig, plotFile, show ):
    '''Save fig if plotFile, show if show, close a saved figure.'''

    if plotFile :
        fig.savefig( plotFile, facecolor = 'w' )

    if show :
        plt.show()
    elif plotFile :
        plt.close( fig )

#--------------------------------------------------------------
def PlotFixedHorizonPredictions( results, observed, node,
                                 figureSize = None,
                                 plotFile = None, show = False ):
    '''Grid of independent panels : rows horizons, columns networks.

    results  : { label : ( predictions, scores ) } as returned by
               GMN.GenerateFixedHorizon, one entry per network.
    observed : Network data DataFrame, first column time.
    node     : column to plot.
    Each panel : observed over the scored rows and that network's
    prediction, both on the observed time axis at the same rows ( the
    predictions index is the 0-based row ). y is shared by all panels.
    Returns the Figure.'''

    figureSize = figureSize or PLOT_PREDICTIONS_SIZE

    labels   = list( results )
    horizons = sorted( results[ labels[ 0 ] ][ 0 ] )
    timeAxis = _TimeAxis( observed.iloc[ :, 0 ] )
    obsCol   = observed[ node ]

    # sharex = True : one x axis for the whole grid, so matplotlib shows
    # tick labels on the bottom row only
    # constrained layout recomputes margins on every window resize, so
    # titles are not clipped ( tight_layout runs once at build time )
    fig, ax = plt.subplots( len( horizons ), len( labels ),
                            sharey = True, sharex = True, squeeze = False,
                            layout = 'constrained' )
    fig.set_size_inches( figureSize )

    for i, h in enumerate( horizons ) :
        for j, label in enumerate( labels ) :
            preds, scores = results[ label ]
            rows = preds[ h ].index
            x    = timeAxis.iloc[ rows ]
            sc   = scores[ ( scores[ 'node' ] == node ) &
                           ( scores[ 'horizon' ] == h ) ].iloc[ 0 ]

            ax[ i, j ].plot( x, obsCol.iloc[ rows ], lw = PLOT_LINEWIDTH,
                             label = 'Observed' )
            ax[ i, j ].plot( x, preds[ h ][ node ].to_numpy(),
                             lw = PLOT_LINEWIDTH, label = 'h=' + str( h ) )
            ax[ i, j ].set_title( f'{label}  h={h}\nrho {sc[ "rho" ]:.3f}'
                                  f'  RMSE {sc[ "RMSE" ]:.4f}',
                                  fontsize = PLOT_FONTSIZE )
            ax[ i, j ].tick_params( labelsize = PLOT_FONTSIZE )
            ax[ i, j ].legend( loc = 'upper left',
                               fontsize = PLOT_LEGEND_FONTSIZE )

    # Bottom row x label : the time series name
    for axis in ax[ -1, : ] :
        axis.set_xlabel( observed.columns[ 0 ], fontsize = PLOT_FONTSIZE )

    fig.suptitle( node + ' : GenerateFixedHorizon',
                  fontsize = PLOT_FONTSIZE )
    _Finish( fig, plotFile, show )

    return fig

#--------------------------------------------------------------
def PlotFixedHorizonMetrics( results, node, figureSize = None,
                             plotFile = None, show = False ):
    '''Two panels, RMSE and rho of node. x is the networks, grouped
       bars per horizon. Returns the Figure.'''

    figureSize = figureSize or PLOT_METRICS_SIZE

    labels   = list( results )
    horizons = sorted( results[ labels[ 0 ] ][ 0 ] )
    width    = 0.8 / len( horizons )

    # Short names N1, N2 ... by network order keep the x labels readable.
    # The mapping to the actual names is a full-width strip below the
    # panels ( room for long names ), outside the plots.
    shortNames = [ f'N{k + 1}' for k in range( len( labels ) ) ]
    mapping    = []
    for short, label in zip( shortNames, labels ) :
        mapping += textwrap.wrap( f'{short}  {label}', MAP_WRAP_WIDTH,
                                  subsequent_indent = ' ' * 4 )

    stripHeight = 0.25 * len( mapping ) + 0.3
    fig = plt.figure( figsize = ( figureSize[ 0 ],
                                  figureSize[ 1 ] + stripHeight ),
                      layout = 'constrained' )
    grid  = fig.add_gridspec( 2, 2, height_ratios = [ figureSize[ 1 ],
                                                       stripHeight ] )
    ax    = [ [ fig.add_subplot( grid[ 0, 0 ] ),
                fig.add_subplot( grid[ 0, 1 ] ) ] ]
    strip = fig.add_subplot( grid[ 1, : ] )
    strip.axis( 'off' )
    strip.text( 0, 1, '\n'.join( mapping ), family = 'monospace',
                fontsize = PLOT_LEGEND_FONTSIZE, va = 'top',
                transform = strip.transAxes )

    for k, metric in enumerate( ( 'RMSE', 'rho' ) ) :
        for i, h in enumerate( horizons ) :
            values = []
            for label in labels :
                scores = results[ label ][ 1 ]
                sel    = scores[ ( scores[ 'node' ] == node ) &
                                 ( scores[ 'horizon' ] == h ) ]
                values.append( sel[ metric ].iloc[ 0 ] if len( sel )
                               else float( 'nan' ) )

            ax[ 0 ][ k ].bar( [ x + i * width for x in range( len( labels ) ) ],
                            values, width, label = 'h=' + str( h ) )

        ax[ 0 ][ k ].set_xticks( [ x + 0.4 - width / 2
                                 for x in range( len( labels ) ) ] )
        ax[ 0 ][ k ].set_xticklabels( shortNames, fontsize = PLOT_FONTSIZE )
        ax[ 0 ][ k ].set_title( node + ' ' + metric, fontsize = PLOT_FONTSIZE )
        ax[ 0 ][ k ].tick_params( axis = 'y', labelsize = PLOT_FONTSIZE )
        ax[ 0 ][ k ].legend( fontsize = PLOT_LEGEND_FONTSIZE )

    _Finish( fig, plotFile, show )

    return fig

#--------------------------------------------------------------
def PlotFixedHorizonGraphs( graphs, target, layout = 'spring',
                            labels = True, figureSize = None,
                            plotFile = None, show = False,
                            verbose = False ):
    '''One figure, one panel per network graph.

    graphs : { label : networkx.DiGraph } in network order.
    Layout : one layout on the union of the graphs, so shared nodes sit at
    the same position in every panel, when the union has at most
    GRAPH_SHARED_MAX_NODES nodes ; else one layout per network ( too
    large for a shared layout to be readable or cheap ).
    The target node is overdrawn red. Returns the Figure.'''

    names  = list( graphs )
    union  = compose_all( graphs.values() )
    shared = None

    if len( union ) <= GRAPH_SHARED_MAX_NODES :
        shared = GraphLayout( union, layout, verbose )

    nCols = min( GRAPH_COLUMNS, len( names ) )
    nRows = -( -len( names ) // nCols )           # ceiling division

    # About 4 x 4.5 inches per panel ; constrained layout keeps titles
    # visible on resize and set_box_aspect keeps each panel square
    if figureSize is None :
        figureSize = ( GRAPH_PANEL_WIDTH * nCols, GRAPH_PANEL_HEIGHT * nRows )

    fig, ax = plt.subplots( nRows, nCols, squeeze = False,
                            layout = 'constrained' )
    fig.set_size_inches( figureSize )

    for k, name in enumerate( names ) :
        axis      = ax[ k // nCols, k % nCols ]
        axis.set_box_aspect( 1 )
        graph     = graphs[ name ]
        positions = shared if shared is not None else \
                    GraphLayout( graph, layout, verbose )
        edges, _  = LongestPathLines( graph, target, 0 )

        draw_networkx( graph, pos = positions, ax = axis,
                       with_labels = labels, arrowsize = GRAPH_ARROW_SIZE,
                       node_size = GRAPH_NODE_SIZE,
                       node_color = GRAPH_NODE_COLOR,
                       width = GRAPH_EDGE_WIDTH, font_size = PLOT_FONTSIZE,
                       horizontalalignment = 'left',
                       verticalalignment = 'baseline' )

        if target in graph :
            draw_networkx_nodes( graph, pos = positions, ax = axis,
                                 nodelist = [ target ],
                                 node_color = GRAPH_TARGET_COLOR,
                                 node_size = GRAPH_NODE_SIZE * 1.5 )

        axis.set_title( f'{name}\n{len( graph )} nodes  '
                        f'{graph.number_of_edges()} edges  '
                        f'longest path {edges}', fontsize = PLOT_FONTSIZE )

    # Hide unused panels in the last row
    for k in range( len( names ), nRows * nCols ) :
        ax[ k // nCols, k % nCols ].axis( 'off' )

    _Finish( fig, plotFile, show )

    return fig

#--------------------------------------------------------------
def PlotFixedHorizon( self ):
    '''Method of class GMN. Plot the last GenerateFixedHorizon() result
       if requested ( showPlot or plotFile ). Nodes are plotColumns, else
       the target. One figure per node.'''

    parameters = self.Parameters

    if not ( parameters.showPlot or len( parameters.plotFile ) ) :
        return

    nodes = list( parameters.plotColumns ) or [ parameters.targetNode ]
    nodes = [ n for n in nodes if n in self.Network.data.columns ]
    label = Path( parameters.networkFile ).stem
    show  = bool( parameters.showPlot )
    fh    = self.FixedHorizon
    out   = None
    if len( parameters.plotFile ) :
        out = str( Path( parameters.outPath ) / parameters.plotFile )

    for node in nodes :
        file = out
        if out and len( nodes ) > 1 :
            file = str( Path( out ).with_suffix( '' ) ) + '_' + node +\
                   Path( out ).suffix

        PlotFixedHorizonPredictions(
            { label : ( fh[ 'predictions' ], fh[ 'scores' ] ) },
            self.Network.data, node, tuple( parameters.figureSize ), file,
            show )
