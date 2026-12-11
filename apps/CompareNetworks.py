#! /usr/bin/env python3
'''Compare network structures by GenerateFixedHorizon predictive fidelity.

usage : CompareNetworks.py -i config.cfg -NW netA.pkl netB.pkl
            [--horizons 2 3 5] [-o results.txt] [-P] [-M] [-G]
            [--layout spring] [-F base.png] [-v] [-L 12]

        CompareNetworks.py -tn Out -nd data.csv -NW netA.pkl netB.pkl ...

Parameters come from the config file -i, or from the Parameters flags
( -tn and -nd required, mode defaults to genfixedhorizon ). With both, a
flag overrides the config file. Only the network file changes per run.
Output is text : stdout and optionally -o.'''

# Python distribution modules
from copy     import copy
from datetime import datetime
from pathlib  import Path
from sys      import stderr
from time     import perf_counter

# Local modules
import gmn
from   gmn.CLI_Parser   import ParseCmdLine
from   gmn.ConfigParser import ReadConfig, ApplyArgs
from   gmn.Parameters   import Parameters
from   gmn.Auxiliary    import Status
from   gmn.Common       import REPORT_NODE_WIDTH, REPORT_COUNT_WIDTH
from   gmn.Plot         import ( PlotFixedHorizonPredictions,
                                 PlotFixedHorizonMetrics,
                                 PlotFixedHorizonGraphs )

#----------------------------------------------------------------------------
def main( argv = None ):
    '''CompareNetworks command line interface.'''

    args      = ParseCmdLine( argv, app = 'compare' )
    startTime = datetime.now()

    if args.plotFile and not Path( args.plotFile ).suffix :
        raise ValueError( 'CompareNetworks: -F needs an extension, '
                          'e.g. base.png' )

    text, results, graphs, data, target = CompareNetworks( args, startTime )

    WriteReport( args, text, startTime )
    PlotComparison( args, results, graphs, data, target, startTime )

    Status( args.verbose, 'done', startTime )
    print( f'Elapsed time {datetime.now() - startTime}' )

#----------------------------------------------------------------------------
def CompareNetworks( args, startTime = None ):
    '''Run GMN with mode = GenFixedHorizon for each network file in
       args.networks, same data and parameters, and report the fidelity.

       Returns ( text, results, graphs, data, target ) : results =
       { label : ( predictions, scores ) } and graphs = { label :
       networkx.DiGraph } in network order, data the Network data of the
       last network, target the target node name.'''

    startTime = startTime or datetime.now()

    # Networks are keyed by file name without extension : duplicates would
    # overwrite each other, so refuse them
    names = [ Path( f ).stem for f in args.networks ]
    dups  = sorted( { n for n in names if names.count( n ) > 1 } )
    if dups :
        raise ValueError( 'CompareNetworks: network files must have '
                          'distinct names ( without extension ) : ' +
                          ' '.join( dups ) )

    # -v is CompareNetworks only : GMN's own verbose is never set
    gmnArgs         = copy( args )
    gmnArgs.verbose = False

    records = {}
    notes   = []

    for index, netFile in enumerate( args.networks, 1 ) :
        tag    = f'[{index}/{len( args.networks )}] {Path( netFile ).stem}'
        record = _RunNetwork( args, gmnArgs, netFile, tag, startTime )
        records[ record[ 'label' ] ] = record

        # Messages other than the per-network longest path line
        for message in record[ 'messages' ] :
            if not message.startswith( 'Longest path' ) and \
               not message.startswith( 'Requested max' ) :
                note = f'{record[ "label" ]} : {message}'
                if note not in notes :
                    notes.append( note )

    last    = records[ names[ -1 ] ]
    text    = FormatReport( args, records, notes )
    results = { label : rec[ 'results' ] for label, rec in records.items() }
    graphs  = { label : rec[ 'graph' ]   for label, rec in records.items() }

    return text, results, graphs, last[ 'data' ], \
           last[ 'parameters' ].targetNode

#----------------------------------------------------------------------------
def _RunNetwork( args, gmnArgs, netFile, tag, startTime ):
    '''Build and run GenerateFixedHorizon for one network file. Returns a
       dict of the results and what FormatReport needs.'''

    verbose = args.verbose

    # Fresh Parameters per network : GMN may overwrite node lib / pred
    if args.configFile :
        parameters = ReadConfig( args )
    else :
        parameters = Parameters()

    # Command line flags over the config file ( GMN applies them again )
    ApplyArgs( args, parameters )

    if parameters.mode.lower() != 'genfixedhorizon' :
        raise ValueError( 'CompareNetworks: config mode must be '
                          'genfixedhorizon, not ' + parameters.mode )

    parameters.networkFile = netFile

    Status( verbose, f'{tag} : build ( load network and data, node setup )',
            startTime )
    G = gmn.GMN( gmnArgs, parameters )
    Status( verbose, f'{tag} : built, {len( G.Network.Graph )} nodes '
                     f'{G.Network.Graph.number_of_edges()} edges', startTime )

    Status( verbose, f'{tag} : run horizons '
                     f'{" ".join( str( h ) for h in args.horizons )}',
            startTime )
    start   = perf_counter()
    results = G.GenerateFixedHorizon( args.horizons, quiet = True )
    runTime = perf_counter() - start
    Status( verbose, f'{tag} : run done in {runTime:.1f} s', startTime )

    return { 'label'      : Path( netFile ).stem,
             'results'    : results,
             'runTime'    : runTime,
             'longest'    : G.LongestPathEdges,
             'graph'      : G.Network.Graph,
             'data'       : G.Network.data,
             'libRange'   : G.FixedHorizon[ 'lib' ],
             'predRange'  : G.FixedHorizon[ 'pred' ],
             'parameters' : G.Parameters,
             'messages'   : G.InitMessages }

#----------------------------------------------------------------------------
def FormatReport( args, records, notes ):
    '''The comparison text : header, then one table per horizon.'''

    labels     = list( records )
    parameters = records[ labels[ -1 ] ][ 'parameters' ]
    libRange   = records[ labels[ -1 ] ][ 'libRange' ]
    predRange  = records[ labels[ -1 ] ][ 'predRange' ]
    results    = { label : records[ label ][ 'results' ] for label in labels }

    # cellWidth : one RMSE or rho cell ; groupWidth : one network group
    cellWidth  = max( 10, ( max( len( x ) for x in labels ) + 3 ) // 2 )
    groupWidth = 2 * cellWidth
    target     = parameters.targetNode
    source     = args.configFile if args.configFile else 'command line'
    lines  = [ 'GenerateFixedHorizon network comparison',
               f'config     : {source}',
               f'data       : {parameters.networkData}',
               f'lib        : {libRange[ 0 ]} {libRange[ 1 ]}        pred : '
               f'{predRange[ 0 ]} {predRange[ 1 ]}',
               f'E          : {parameters.E}            tau  : '
               f'{parameters.tau}        exclusionRadius : '
               f'{parameters.exclusionRadius}',
               f'target     : {target}',
               f'horizons   : {" ".join( str( h ) for h in args.horizons )}',
               'networks   : ' + ''.join( f'{label:<{groupWidth}s}'
                                          for label in labels ),
               'run time   : ' + ''.join(
                   f'{records[ label ][ "runTime" ]:<{groupWidth}.1f}'
                   for label in labels ) + '( s )',
               'longest    : ' + ''.join(
                   f'{records[ label ][ "longest" ]:<{groupWidth}d}'
                   for label in labels ) + '( path to target, edges )' ]
    lines += notes

    horizons = sorted( results[ labels[ 0 ] ][ 0 ] )
    nodes    = []
    for label in labels :
        for node in results[ label ][ 1 ][ 'node' ].unique() :
            if node not in nodes :
                nodes.append( node )

    for horizon in horizons :
        lines += [ '', f'Horizon {horizon}',
                   ' ' * ( REPORT_NODE_WIDTH + 1 + REPORT_COUNT_WIDTH ) +
                   ''.join( f'{label:>{groupWidth}s}'
                                        for label in labels ),
                   f'{"node":<{REPORT_NODE_WIDTH}s} '
                   f'{"n":<{REPORT_COUNT_WIDTH}s}' +
                   ''.join( f'{"RMSE":>{cellWidth}s}{"rho":>{cellWidth}s}'
                            for label in labels ) ]

        for node in nodes :
            cells = ''
            count = ''
            for label in labels :
                scores   = results[ label ][ 1 ]
                selected = scores[ ( scores[ 'node' ] == node ) &
                                   ( scores[ 'horizon' ] == horizon ) ]
                if len( selected ) :
                    count  = str( int( selected[ 'n' ].iloc[ 0 ] ) )
                    cells += f'{selected[ "RMSE" ].iloc[ 0 ]:>{cellWidth}.4f}'
                    cells += f'{selected[ "rho" ].iloc[ 0 ]:>{cellWidth}.4f}'
                else :
                    cells += f'{"-":>{cellWidth}s}{"-":>{cellWidth}s}'

            name = node + ( ' *' if node == target else '' )
            lines.append( f'{name:<{REPORT_NODE_WIDTH}s} '
                         f'{count:<{REPORT_COUNT_WIDTH}s}{cells}' )

        ranked = []
        for label in labels :
            scores   = results[ label ][ 1 ]
            selected = scores[ ( scores[ 'node' ] == target ) &
                               ( scores[ 'horizon' ] == horizon ) ]
            if len( selected ) :
                ranked.append( ( selected[ 'RMSE' ].iloc[ 0 ], label ) )
        ranked.sort()
        lines.append( f'Target {target} RMSE, best first : ' +
                      '  '.join( f'{label} ( {rmse:.4f} )'
                                 for rmse, label in ranked ) )

    return '\n'.join( lines )

#----------------------------------------------------------------------------
def WriteReport( args, text, startTime ):
    '''Print the report ; also write it to -o when given.'''

    print( text )

    if args.reportFile :
        Path( args.reportFile ).write_text( text + '\n' )
        Status( args.verbose, f'wrote {args.reportFile}', startTime )

#----------------------------------------------------------------------------
def PlotComparison( args, results, graphs, data, target, startTime ):
    '''The requested plots ( -P, -M, -G ) : shown, or written with -F.'''

    if not ( args.plotPredictions or args.plotMetrics or args.plotGraphs ) :
        return

    verbose = args.verbose
    show    = args.plotFile is None

    # Prediction and graph plots hold one panel per network : keep the
    # first plotLimit networks. Metrics are bars and scale, so unlimited.
    limit        = args.plotLimit
    nShown       = len( results ) if limit <= 0 else \
                   min( limit, len( results ) )
    keep         = list( results )[ : nShown ]
    shownResults = { label : results[ label ] for label in keep }
    shownGraphs  = { label : graphs[ label ]  for label in keep }

    if nShown < len( results ) and ( args.plotPredictions or
                                     args.plotGraphs ) :
        print( f'plotLimit {limit} : prediction and graph plots show the '
               f'first {nShown} of {len( results )} networks', file = stderr )

    if args.plotPredictions :
        Status( verbose, f'render predictions ( {nShown} networks )',
                startTime )
        PlotFixedHorizonPredictions(
            shownResults, data, target,
            plotFile = _PlotFileName( args.plotFile, 'predictions' ),
            show = False )

    if args.plotMetrics :
        Status( verbose, f'render metrics ( {len( results )} networks )',
                startTime )
        PlotFixedHorizonMetrics(
            results, target,
            plotFile = _PlotFileName( args.plotFile, 'metrics' ),
            show = False )

    if args.plotGraphs :
        Status( verbose, f'render graphs ( {nShown} networks, layout '
                         f'{args.layout} )', startTime )
        PlotFixedHorizonGraphs(
            shownGraphs, target, args.layout, labels = not args.noLabels,
            plotFile = _PlotFileName( args.plotFile, 'graphs' ),
            show = False, verbose = verbose )

    if show :
        import matplotlib.pyplot as plt
        plt.show()

#----------------------------------------------------------------------------
def _PlotFileName( plotFile, kind ):
    '''base.png -> base_kind.png ; None when plotting to the screen.'''

    if not plotFile :
        return None

    base = Path( plotFile )

    return str( base.with_name( f'{base.stem}_{kind}{base.suffix}' ) )

#----------------------------------------------------------------------------
if __name__ == "__main__":
    main()
