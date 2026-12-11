
# Python distribution modules
import pickle

# Community modules
from networkx import topological_sort, DiGraph

# Local modules 
from .Node      import Node
from .Auxiliary import ReadDataFrame

#---------------------------------------------------------------
#---------------------------------------------------------------
class Network:
    '''
    Network object instantiated from GMN.__init__. Stored in GMN.Network.

    Reads networkx DiGraph file from CreateNetwork.py

    Loads Network data if Parameters.networkData specified. This is default
    data for Nodes. Node will override data if a node configuration file
    is specified (a file in Node.configPath named NodeName.cfg) and the node
    configuration file specifies a Node.data filename.

    Creates Node objects corresponding to GMN.Network.nodes (networkx DiGraph 
    nodes). The Node class objects are stored as "attributes"
    ( dict { 'Node' : Node Object } ) in the corresponding self.Graph.nodes. 
    '''

    def __init__( self, args, parameters ):
        '''Constructor'''
        self.Parameters        = parameters
        self.Graph             = None
        self.NetworkMap        = None
        self.TopologicalSorted = None # Flat node list; also dispatch order
        self.data              = None # All input data subset to dataColumns
        self.dataColumns       = None # time + TopologicalSorted nodes
        self.dataLib_i         = None # indices to subset data "library"
        self.timeColumnName    = None

        # Read network graph : either networkx.DiGraph or dict
        graphFile = parameters.networkFile
        with open( graphFile, 'rb' ) as f :
            GraphObject = pickle.load( f )

            if isinstance( GraphObject, dict ) :
                # dict from CreateNetwork.py
                self.Graph      = GraphObject[ 'Graph' ]
                self.NetworkMap = GraphObject[ 'Map'   ] # Not used

            elif isinstance( GraphObject, DiGraph ) :
                self.Graph = GraphObject # networkx.DiGraph

            else :
                errMsg = "Network.__init__(): graph object from " +\
                         graphFile + " is not dict() or DiGraph."
                raise ValueError( errMsg )

            if args.DEBUG :
                print( '-> Network.__init__()', flush = True )
                self.Parameters.Print()

                print( 'Graph.nodes : ---------------------' )
                print( self.Graph.nodes, flush = True )
                print( 'NetworkMap : ----------------------' )
                print( self.NetworkMap, flush = True )

                if parameters.showPlot :
                    import matplotlib.pyplot as plt
                    from   networkx import draw, shell_layout
                    plt.figure()
                    draw( self.Graph,
                          pos = shell_layout( self.Graph ),
                          node_size = 30, with_labels = True,
                          font_size = 14, font_weight = 'bold', alpha = 0.5 )
                    plt.show()

        # maxNodes : replace the Graph with its first maxNodes nodes
        if parameters.maxNodes is not None :
            self.Graph = Network.SubsetGraph( self.Graph, parameters.maxNodes,
                                              parameters.targetNode )

            if args.verbose :
                print( f'Network: maxNodes {parameters.maxNodes} : '
                       f'{len( self.Graph )} nodes', flush = True )

        # Sort for execution order : target node last
        # Note: topological_sort() returns a generator, store in list for reuse
        self.TopologicalSorted = list( topological_sort( self.Graph ) )

        # INVARIANT (licenses flat, barrier-free dispatch in GMN.Generate):
        # at timestep t every node reads only t-1 outputs (GMN.lastDataOut),
        # never a same-step sibling's output. Nodes are therefore mutually
        # independent within a step, so TopologicalSorted doubles as the
        # flat node list and its order does not affect results. No antichain
        # layering is needed this iteration. See Schedule.RunStep().

        # Load Network data as Pandas DataFrame
        if parameters.networkData and not parameters.networkData.isspace() :
            self.data = ReadDataFrame( parameters.networkData,
                                       verbose = args.verbose )

            if self.data.shape[0] <= parameters.predictionStart - 1:
                errMsg = "Network.__init__(): Nummber of data rows " +\
                         str( self.data.shape[0] ) +\
                         " is less than predictionStart " +\
                         str( parameters.predictionStart )
                raise RuntimeError( errMsg )

            if "generate" in parameters.mode.lower() :
                # Indices for "data library" from index 1 to predictionStart
                self.dataLib_i = range( parameters.predictionStart )
            else :
                # Forecast mode : all data since lib & pred are specified
                self.dataLib_i = range( self.data.shape[0] )

            if args.DEBUG :
                print( "Network.__init__() Loaded",
                       parameters.networkData, " shape :",
                       str( self.data.shape ) )
                print( self.data.iloc[ self.dataLib_i ].tail(2), flush = True )

        self.timeColumnName = self.data.columns[0] # PRESUME column 1 is time

        # Subset self.data to network nodes
        self.dataColumns = [self.timeColumnName] + self.TopologicalSorted
        self.data = self.data.loc[:, self.dataColumns]

        # Instantiate Node objects. Store in self.Graph.nodes[ nodeName ]
        #   networkx.org/documentation/stable/reference/classes/digraph.html#
        for nodeName in self.Graph :
            # Node constructor can override Network data
            newNode = Node( args, self, nodeName )

            # Assign newNode object as attribute to this Graph node
            self.Graph.nodes[ nodeName ][ 'Node' ] = newNode

        # Validate all Nodes have data
        for nodeName in self.Graph:
            node = self.Graph.nodes[ nodeName ]['Node']

            if node.data is None:
                errMsg = "Network.__init__(): Node" + node.name +\
                         " has no data."
                raise RuntimeError( errMsg )

    #---------------------------------------------------------------
    @staticmethod
    def SubsetGraph( graph, maxNodes, targetNode ):
        '''First maxNodes nodes of graph in insertion order, plus targetNode
           ( one extra node ) when it was not among them. Edges to dropped
           nodes disappear, so surviving nodes lose those inputs.

           Arguments:
               graph      : networkx.DiGraph.
               maxNodes   : int >= 1. Nodes to keep.
               targetNode : str. Always kept; ignored if empty or not in graph.

           Returns:
               graph itself if maxNodes >= node count, else a new DiGraph.
        '''

        if maxNodes < 1 :
            raise ValueError( 'SubsetGraph(): maxNodes must be >= 1' )

        nodes = list( graph.nodes )

        if maxNodes >= len( nodes ) :
            return graph

        keep = nodes[ : maxNodes ]

        # target is always kept : the maxNodes + 1 case
        if targetNode in graph and targetNode not in keep :
            keep.append( targetNode )

        # Why not graph.subgraph( keep ).copy() : subgraph() stores keep as a
        # set, and when the kept nodes are fewer than half the graph networkx
        # iterates that set, whose order changes with the per-process string
        # hash seed. Node order feeds TopologicalSorted and dataColumns, so
        # maxNodes results varied from run to run.
        # Fix : build the subset directly, touching only the kept nodes and
        # their in-edges ( cost independent of the full graph size, which can
        # be large ). Nodes are added in keep order. Edges are added grouped by
        # target node, walking graph.pred in its own order, so every node's
        # predecessor order ( its input column order ) is exactly as in graph.
        # Successor order may differ ; it does not affect results ( see the
        # INVARIANT in Network ). Attribute dicts are copied, so Node objects
        # stored later never reach the full graph.
        subset = graph.__class__()
        subset.graph.update( graph.graph )
        subset.add_nodes_from( ( n, dict( graph.nodes[ n ] ) ) for n in keep )

        for v in keep :
            for u, data in graph.pred[ v ].items() :
                if u in subset :
                    subset.add_edge( u, v, **data )

        return subset
