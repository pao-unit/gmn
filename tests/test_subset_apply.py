# SubsetGraph ( Network maxNodes ) and ApplyArgs ( args over Parameters )
# unit tests. Pure python / networkx : no pyEDM, no data, always-on.

from networkx import DiGraph

import gmn
from gmn.Network      import Network
from gmn.ConfigParser import ApplyArgs

#----------------------------------------------------------------------
def _Graph():
    '''Insertion order A B C D Out ; edges A->B, B->C, C->D, D->Out,
       A->Out.'''

    G = DiGraph()
    G.add_nodes_from( [ 'A', 'B', 'C', 'D', 'Out' ] )
    G.add_edges_from( [ ( 'A', 'B' ), ( 'B', 'C' ), ( 'C', 'D' ),
                        ( 'D', 'Out' ), ( 'A', 'Out' ) ] )
    return G

#----------------------------------------------------------------------
def test_subset_first_nodes_in_insertion_order():
    '''maxNodes keeps the first N nodes ; edges to dropped nodes vanish.'''

    G = Network.SubsetGraph( _Graph(), 3, '' )

    assert list( G.nodes ) == [ 'A', 'B', 'C' ]
    assert set( G.edges ) == { ( 'A', 'B' ), ( 'B', 'C' ) }

#----------------------------------------------------------------------
def test_subset_target_added_when_outside():
    '''targetNode outside the first N is kept : N + 1 nodes ; inside the
       first N it is not duplicated.'''

    G = Network.SubsetGraph( _Graph(), 2, 'Out' )
    assert set( G.nodes ) == { 'A', 'B', 'Out' }
    assert ( 'A', 'Out' ) in G.edges

    G = Network.SubsetGraph( _Graph(), 2, 'B' )
    assert list( G.nodes ) == [ 'A', 'B' ]

#----------------------------------------------------------------------
def test_subset_noop_and_invalid():
    '''maxNodes >= node count returns the graph itself ; < 1 raises ; an
       unknown or empty targetNode is ignored.'''

    G = _Graph()

    assert Network.SubsetGraph( G, 5,  'Out' ) is G
    assert Network.SubsetGraph( G, 50, 'Out' ) is G
    assert list( Network.SubsetGraph( G, 2, 'nope' ).nodes ) == [ 'A', 'B' ]

    for bad in ( 0, -1 ) :
        try :
            Network.SubsetGraph( G, bad, 'Out' )
        except ValueError :
            continue
        raise AssertionError( 'maxNodes < 1 did not raise' )

#----------------------------------------------------------------------
def test_subset_does_not_mutate_original():
    '''Node objects are stored as graph node attributes after subsetting :
       the full graph must not see them.'''

    G = _Graph()
    S = Network.SubsetGraph( G, 2, 'Out' )
    S.nodes[ 'A' ][ 'Node' ] = object()

    assert 'Node' not in G.nodes[ 'A' ]
    assert len( G ) == 5

#----------------------------------------------------------------------
def test_apply_args_none_leaves_parameters():
    '''Absent CLI flags ( None ) must not clobber Parameters / config.'''

    P         = gmn.Parameters()
    P.cores   = 8
    P.backend = 'parallel'
    P.kernel  = False

    ApplyArgs( gmn.CLI_Parser.ParseCmdLine( [] ), P )

    assert P.cores   == 8
    assert P.backend == 'parallel'
    assert P.kernel  is False
    assert P.chunks is None and P.kdWorkers is None and P.maxNodes is None

#----------------------------------------------------------------------
def test_apply_args_explicit_wins():
    '''Explicit CLI values override Parameters, including --noKernel.'''

    P    = gmn.Parameters()
    args = gmn.CLI_Parser.ParseCmdLine( [ '-c', '2', '-b', 'parallel',
                                          '-ch', '5', '-kw', '3',
                                          '-nK', '-mn', '4' ] )
    ApplyArgs( args, P )

    assert P.cores     == 2
    assert P.backend   == 'parallel'
    assert P.chunks    == 5
    assert P.kdWorkers == 3
    assert P.kernel    is False
    assert P.maxNodes  == 4

#----------------------------------------------------------------------
def test_subset_order_independent_of_hash_seed():
    '''Node and predecessor orders of the subset follow the full graph,
       not a set ( which varies with PYTHONHASHSEED ). The
       subset is under half the graph, the case that used a set.'''

    G = DiGraph()
    G.add_nodes_from( [ 'A', 'B', 'C', 'D', 'E', 'F', 'Out' ] )
    # Out predecessors added C, A, B : not node order
    G.add_edges_from( [ ( 'C', 'Out' ), ( 'A', 'Out' ), ( 'B', 'Out' ),
                        ( 'A', 'B' ), ( 'F', 'A' ) ] )

    S = Network.SubsetGraph( G, 3, 'Out' )

    assert list( S.nodes ) == [ 'A', 'B', 'C', 'Out' ]
    assert list( S.predecessors( 'Out' ) ) == [ 'C', 'A', 'B' ]
    assert set( S.successors( 'A' ) ) == { 'Out', 'B' }
    assert 'F' not in S and 'F' in G         # original untouched
