# GenerateFixedHorizon tests : h = 2 against Generate, the longest-path
# message, the node frame at an origin, plots and time alignment, and
# Generate / Forecast output unchanged ( reference captured at the commit
# before GenerateFixedHorizon, tests/fixtures/ ).

# Python distribution modules
import json
import os
import sys

# Community modules
import matplotlib
matplotlib.use( 'Agg' )
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

# Local modules
import gmn
from gmn.CLI_Parser   import ParseCmdLine
from gmn.ConfigParser import ReadConfig
from gmn.Auxiliary    import LongestPathLines

REPO = os.path.dirname( os.path.dirname( os.path.abspath( __file__ ) ) )

#----------------------------------------------------------------------
def _Gmn( tmp_path, mode, gmnExtra = '', edm = '', kernel = False ):
    '''GMN on the ABCD network, E 5 tau -3, Simplex.'''

    cfg = tmp_path / 'run.cfg'
    cfg.write_text( f"""[GMN]
mode = {mode}
{gmnExtra}kernel = {kernel}
[I/O]
showPlot = False
[Network]
targetNode = Out
file = {REPO}/output/ABCD_Network_E5_tau-3_CCM.pkl
data = {REPO}/data/TestData_ABCD.csv
[Node]
function = Simplex
[EDM]
E = 5
Tp = 1
tau = -3
{edm}""" )

    args = ParseCmdLine( argv = [ '-i', str( cfg ) ] )

    return gmn.GMN( args, ReadConfig( args ) ), cfg

#----------------------------------------------------------------------
def test_h2_first_origin_equals_generate( tmp_path ):
    '''Step 2 from the first origin ( lib end ) is Generate step 2.'''

    G, _ = _Gmn( tmp_path, 'genfixedhorizon',
                 edm = 'lib = 1 700\npred = 701 740\n' )
    preds, _ = G.GenerateFixedHorizon( 2, quiet = True )

    R, _ = _Gmn( tmp_path, 'generate',
                 gmnExtra = 'predictionStart = 700\npredictionLength = 3\n' )
    R.Generate()

    # row t = 702 is 0-based index 701
    for node in G.Network.TopologicalSorted :
        assert np.isclose( preds[ 2 ].loc[ 701, node ],
                           R.DataOut[ node ].iloc[ 1 ], atol = 1E-9 )

#----------------------------------------------------------------------
def test_longest_path_message():
    '''Longest path, node order, and the short-horizon second line.'''

    g = nx.DiGraph( [ ( 'C', 'D' ), ( 'D', 'A' ), ( 'A', 'B' ),
                      ( 'B', 'Out' ), ( 'D', 'B' ), ( 'X', 'Z' ) ] )

    edges, lines = LongestPathLines( g, 'Out', 5 )
    assert edges == 4 and len( lines ) == 1
    assert lines[ 0 ].startswith( 'Longest path to Out : 4 ( C D A B Out )' )
    assert 'horizons >= 4' in lines[ 0 ]

    edges, lines = LongestPathLines( g, 'Out', 2 )
    assert len( lines ) == 2
    assert lines[ 1 ].startswith( 'Requested max horizon 2 < 4' )

#----------------------------------------------------------------------
def test_node_frame_observed_plus_generated( tmp_path ):
    '''At the last origin a pyEDM node frame is the observed rows up to
       the origin, then the appended generated rows.'''

    G, _ = _Gmn( tmp_path, 'genfixedhorizon',
                 edm = 'lib = 1 700\npred = 701 740\n' )
    G.GenerateFixedHorizon( 2, quiet = True )

    node   = G.Network.Graph.nodes[ 'A' ][ 'Node' ]
    origin = 738                           # P1 - hMin
    cols   = list( node.obsData.columns )

    assert node.data.shape[ 0 ] == origin + 1   # h - 1 appended rows
    # Time turns float when generated rows ( Time nan ) are appended
    assert np.allclose( node.data[ cols ].iloc[ : origin ].to_numpy(),
                        node.obsData.iloc[ : origin ].to_numpy() )
    assert node.data[ 'A' ].iloc[ origin : ].notna().all()

#----------------------------------------------------------------------
def test_plots_and_alignment( tmp_path ):
    '''Panel grid, series, files, time alignment ; no figure without a
       plot flag.'''

    sys.path.insert( 0, os.path.join( REPO, 'apps' ) )
    import CompareNetworks as CN
    from gmn.Plot import ( PlotFixedHorizonPredictions,
                           PlotFixedHorizonMetrics )

    G, cfg = _Gmn( tmp_path, 'genfixedhorizon', kernel = True,
                   edm = 'lib = 1 700\npred = 701 740\n' )
    preds, scores = G.GenerateFixedHorizon( [ 2, 3 ], quiet = True )

    # Row t holds the step h output of origin t - h : at the first origin
    # ( 700 ) Generate step 3 is the h = 3 prediction of row 703
    sub = tmp_path / 'gen'               # separate cfg : cfg is per call
    sub.mkdir()
    R, _ = _Gmn( sub, 'generate', kernel = True,
                 gmnExtra = 'predictionStart = 700\npredictionLength = 3\n' )
    R.Generate()
    assert np.isclose( preds[ 3 ].loc[ 702, 'Out' ],
                       R.DataOut[ 'Out' ].iloc[ 2 ], atol = 1E-6 )

    data    = G.Network.data
    results = { 'netA' : ( preds, scores ), 'netB' : ( preds, scores ) }
    plt.close( 'all' )
    fig = PlotFixedHorizonPredictions( results, data, 'Out',
                                          plotFile = str( tmp_path / 'p.png' ) )
    # figure closed after save : reopen axes from the returned object
    axes = fig.axes
    assert len( axes ) == 4                 # 2 horizons x 2 networks

    for ax, h in zip( axes, [ 2, 2, 3, 3 ] ):
        obsLine, predLine = ax.lines
        rows = preds[ h ].index
        assert np.array_equal( predLine.get_xdata(),
                               data[ 'Time' ].iloc[ rows ].to_numpy() )
        assert np.array_equal( obsLine.get_xdata(), predLine.get_xdata() )
        assert np.allclose( predLine.get_ydata(), preds[ h ][ 'Out' ] )

    PlotFixedHorizonMetrics( results, 'Out',
                                plotFile = str( tmp_path / 'm.png' ) )
    assert ( tmp_path / 'p.png' ).exists() and ( tmp_path / 'm.png' ).exists()

    # CompareNetworks with no plot flag creates no figure
    plt.close( 'all' )
    net = os.path.join( REPO, 'output', 'ABCD_Network_E5_tau-3_CCM.pkl' )
    CN.main( [ '-i', str( cfg ), '-NW', net ] )
    assert plt.get_fignums() == []

#----------------------------------------------------------------------
def test_generate_forecast_unchanged( tmp_path ):
    '''Generate & Forecast output equals the reference captured before
       GenerateFixedHorizon was added.'''

    ref = json.load( open( os.path.join( REPO, 'tests', 'fixtures',
                                         'generate_forecast_reference.json' ) ) )

    for mode, extra, edm in (
        ( 'Generate', 'predictionStart = 700\npredictionLength = 20\n', '' ),
        ( 'Forecast', 'predictionStart = 700\npredictionLength = 300\n',
          'lib = 1 700\npred = 701 1000\n' ) ) :
        G, _ = _Gmn( tmp_path, mode, gmnExtra = extra, edm = edm )
        G.Generate() if mode == 'Generate' else G.Forecast()

        for col in ( 'A', 'Out' ) :
            got = [ round( float( G.DataOut[ col ].iloc[ i ] ), 5 )
                    for i in ( 0, 5, -1 ) ]
            assert np.allclose( got, ref[ mode ][ col ], atol = 1E-5,
                                equal_nan = True )
