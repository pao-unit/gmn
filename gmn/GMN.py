
# Python distribution modules
from datetime import datetime
from pathlib  import Path

# Community modules
from pandas   import DataFrame, concat
from numpy    import full, nan, arange
from pyEDM    import ComputeError

# Local modules 
from .Network      import Network
from .Common       import MIN_SCORED_TARGETS
from .Auxiliary    import ( TimeExtension, Horizons, ResolveLibPred,
                            LongestPathLines )
from .CLI_Parser   import ParseCmdLine
from .ConfigParser import ReadConfig, ApplyArgs
from .Schedule     import ( PoolWidth, ChunkCount, ChunkNodes,
                            MakeWorkerPool, RunStep )

#-----------------------------------------------------------------------
class GMN:
    '''Class for Generative Manifold Networks (GMN)
       ../apps/Run.py is a CLI to instantiate, configure and Run GMN.
    '''

    # import Plot as a GMN class method
    from .Plot import Plot, PlotFixedHorizon

    #-------------------------------------------------------------------
    def __init__( self,
                  args        = None,  parameters = None,
                  configFile  = None,  configDir  = None,
                  dataOutFile = None,
                  showPlot    = None,  plotType   = None,
                  plotColumns = None,  plotFile   = None,
                  figureSize  = None,  verbose    = False, debug = False ):

        '''Constructor

        Full configuration is performed by instantiating GMN with
        args from .CLI_Parser.ParseCmdLine and parameters from
        from .ConfigParser.ReadConfig.

        Constructor arguments and args are "external" : I/O, plotting,
        verbosity and where the config file is. Everything that defines
        or tunes the run ( backend, kernel, cores, chunks, kdWorkers,
        maxNodes ... ) is "internal" and lives in Parameters. In an
        interpreter session set them on a Parameters object :
            P = Parameters(); P.cores = 8; GMN( parameters = P )

        If args is None GMN.__init__ arguments partially populate args.
        If parameters is None the Parameters object is read from the
        config file named by args.configFile via ReadConfig(). A config
        file is not required when parameters is given.

        Precedence : Parameters default < config file < args. See
        ConfigParser.ApplyArgs().
        '''

        if args is None:
            args = ParseCmdLine( argv = [] ) # set default args
            # Insert constructor arguments into args
            args.configFile  = configFile
            args.configDir   = configDir
            # None : not given, so Parameters keep their value
            args.dataOutFile = dataOutFile
            args.showPlot    = showPlot
            args.plotType    = plotType
            args.plotColumns = plotColumns
            args.plotFile    = plotFile
            args.figureSize  = figureSize
            args.verbose     = verbose
            args.DEBUG       = debug

        # A config file is required only when no Parameters were given :
        # a Parameters object ( RunNoConfig, interpreter ) stands alone
        if parameters is None:
            # An app's args may not carry configDir or configFile
            if getattr( args, 'configDir', None ) is None and \
               getattr( args, 'configFile', None ) is None:
                raise RuntimeError( 'GMN(): configFile or parameters '
                                    'is required.' )

            parameters = ReadConfig( args )

        # Explicit CLI values win over the config file : the one merge
        # point for every entry path
        ApplyArgs( args, parameters )

        if parameters.backend.lower() not in ( 'serial', 'parallel' ) :
            raise ValueError( 'GMN(): invalid backend : ' +
                              str( parameters.backend ) )

        self.args        = args        # command line args
        self.Parameters  = parameters  # args.configFile Parameters
        self.Network     = None
        self.DataOut     = None
        self.lastDataOut = None

        # Set by GenerateFixedHorizon() : init messages, edge count of the
        # longest path to the target, and the last run's lib / pred /
        # predictions / scores
        self.InitMessages     = []
        self.LongestPathEdges = 0
        self.FixedHorizon     = None

        if args.DEBUG :
            import faulthandler
            faulthandler.enable()

        # Instantiate Network : Read DiGraph and instantiate nodes
        self.Network = Network( args, parameters )

        # Kernel setup : freeze each eligible node's float32 library once
        # ( before the time loop ). Ineligible nodes keep KernelLib None
        # and fall back to pyEDM. No-op unless Parameters.kernel is set.
        # Kernel is ON by default. --noKernel reverts ALL nodes to the
        # pyEDM node functions.
        # genfixedhorizon sets up the kernel in GenerateFixedHorizon(), once
        # lib & pred are resolved.
        if parameters.kernel and parameters.mode.lower() != 'genfixedhorizon' :
            nKernel = 0
            for nodeName in self.Network.TopologicalSorted :
                node = self.Network.Graph.nodes[ nodeName ]['Node']
                node.KernelSetup()
                if node.KernelLib is not None :
                    nKernel += 1

            if args.verbose :
                print( f'GMN: kernel enabled for {nKernel} / '
                       f'{len( self.Network.TopologicalSorted )} nodes '
                       f'( rest use pyEDM fallback )' )

        # Allocate DataFrame for output data.
        self.DataOut = DataFrame( columns = self.Network.dataColumns,
                                  dtype = float )

    #-------------------------------------------------------------------
    def Generate( self ):
        '''Execute GMN generative loop for predictionLength steps
           calling the Generate() method of each Network Node. 
        '''

        if self.args.verbose or self.args.DEBUG :
            start = datetime.now()
            print( f'-> GMN:Generate() {start}', flush = True )

        # Local References for convenience and readability
        Network  = self.Network
        Graph    = self.Network.Graph
        nodeList = self.Network.TopologicalSorted # flat node set (order N/A)

        # Column-position map for the vectorized per-step commit : build the
        # step output row as a numpy array indexed here, then wrap it into a
        # DataFrame in one call ( no per-cell pandas writes ).
        dataColumns = self.Network.dataColumns
        colPos      = { name : i for i, name in enumerate( dataColumns ) }

        # Partition the node set once : reused every timestep. --chunks
        # overrides the fixed ( 4 x cores ) default via ChunkCount().
        chunkCount = ChunkCount( len( nodeList ), self.Parameters.cores,
                                 self.Parameters.chunks )
        chunks     = ChunkNodes( nodeList, chunkCount )

        # Select backend : serial (default) ; parallel is opt-in and not
        # beneficial for the kernel at typical per-node costs.
        # PoolWidth() -> 1 (single-node networks) yields a None pool, i.e.
        # the serial fallback, from MakeWorkerPool().
        if self.Parameters.backend.lower() == 'serial' :
            pool = None
        else :
            poolWidth = PoolWidth( len( nodeList ),
                                   self.Parameters.cores )
            pool      = MakeWorkerPool( poolWidth )

        # Persistent pool lives for the whole run. try / finally guarantees
        # shutdown() on normal exit and on exception.
        try :
            # Time Loop : strictly serial; step t depends on step t-1.
            for t_i in range( self.Parameters.predictionLength ):
                if self.args.DEBUG :
                    print( "===================== GMN Time:", t_i,
                           "=================================", flush = True )

                # Flat dispatch : all nodes run against the t-1 lastDataOut.
                # Single sync point at the gather; no per-layer barriers.
                results = RunStep( pool, Graph, chunks, self.lastDataOut )

                # Vectorized commit : fill a numpy row by column position,
                # then build the single-row DataFrame in one construction.
                row = full( len( dataColumns ), nan )

                for nodeName, val in results :
                    row[ colPos[ nodeName ] ] = val

                NodeOutput = DataFrame( [ row ], columns = dataColumns )

                # Step output becomes t-1 input; append to DataOut.
                self.lastDataOut = NodeOutput
                self.DataOut     = concat( [ self.DataOut, NodeOutput ] )

        finally :
            # Release worker threads (no-op for the serial fallback).
            if pool is not None :
                pool.shutdown()

        # if factor != 1 apply : factor is a Network-level Parameter
        # ( the prior 'node' loop variable no longer exists here )
        if self.Parameters.factor != 1 :
            self.DataOut = self.DataOut.mul( self.Parameters.factor )

        # Insert time column to DataOut
        # PRESUMED Network data column 1 is time
        newTime = TimeExtension(
            Network.data.iloc[ Network.dataLib_i ][ Network.timeColumnName ],
            self.Parameters.predictionLength )

        self.DataOut[ Network.timeColumnName ] = newTime

        # Reset DataFrame row labels to default 0-offset integers
        self.DataOut = self.DataOut.reset_index( drop = True )

        if self.args.verbose or self.args.DEBUG :
            end = datetime.now()
            print( f'<- GMN:Generate() {end}  :  {end-start}', flush = True )

        self.Output()

    #-------------------------------------------------------------------
    def Forecast( self ):
        '''Execute GMN forecast calling the Forecast() method of each 
           Network Node. It is presumed that lib & pred are specified.
        '''

        if self.args.verbose or self.args.DEBUG :
            start = datetime.now()
            print( f'-> GMN:Forecast() {start}', flush = True )

        # Local References for convenience and readability
        Network = self.Network
        Graph   = self.Network.Graph

        # Network Loop
        for nodeName in Network.TopologicalSorted :
            node = Graph.nodes[ nodeName ]['Node']

            if self.args.DEBUG :
                print( "GMN:Forecast Network Loop:", nodeName )
                print( 'columns:', node.Parameters.columns, ':',
                       'target',   node.Parameters.target, flush = True )

            # Call node Forecast method and store in DataOut
            self.DataOut[ nodeName ] = node.Forecast()[1]

            if nodeName == Network.TopologicalSorted[0] :
                # Copy time values : only on first node
                self.DataOut[ Network.timeColumnName ] = node.Forecast()[0]

        # Reset DataFrame row labels to default 0-offset integers
        self.DataOut = self.DataOut.reset_index( drop = True )

        if self.args.verbose or self.args.DEBUG :
            end = datetime.now()
            print( f'<- GMN:Forecast() {end}  :  {end-start}', flush = True )

        self.Output()

    #-------------------------------------------------------------------
    def GenerateFixedHorizon( self, horizons = 2, quiet = False ):
        '''Rolling fixed-horizon generation, scored against observed data.

        For every origin o in the pred interval each node restarts from
        the observed rows 1..o, free-runs max( horizons ) steps with
        network feedback ( as Generate() ) and the step h output is the
        prediction of row o + h. lib is fixed : never changed or clipped.

        horizons : int or list of int, each >= 2 ( 1 is Forecast ).
        quiet    : do not print the init messages ( always in
                   self.InitMessages ).

        Returns ( predictions, scores ) :
          predictions : { h : DataFrame } time column + node columns over
                        the scored target rows. Row t holds the step h
                        output of origin t - h. DataFrame index is the
                        0-based row position in Network.data.
          scores      : DataFrame node, horizon, n, RMSE, rho
        '''

        parameters = self.Parameters
        network    = self.Network
        graph      = network.Graph
        data       = network.data
        nodeList   = network.TopologicalSorted
        target     = parameters.targetNode
        messages   = []

        if parameters.mode.lower() != 'genfixedhorizon' :
            raise ValueError( 'GMN.GenerateFixedHorizon(): mode must be '
                              'genfixedhorizon, not ' + parameters.mode )

        if target not in graph :
            raise ValueError( 'GMN.GenerateFixedHorizon(): targetNode ' +
                              target + ' is not in the network.' )

        hList = Horizons( horizons )
        hMin, hMax = hList[ 0 ], hList[ -1 ]

        L0, L1, P0, P1 = ResolveLibPred( parameters.lib, parameters.pred,
                                         data.shape[ 0 ], messages )
        libStr  = f'{L0} {L1}'
        predStr = f'{P0} {P1}'

        # First scored target row and count, per horizon
        tStart = { h : max( P0, L1 + h ) for h in hList }

        for h in hList :
            n = P1 - tStart[ h ] + 1
            if n < MIN_SCORED_TARGETS :
                raise ValueError( f'GMN.GenerateFixedHorizon(): horizon {h}'
                                  f' has {n} scored targets, fewer than '
                                  f'{MIN_SCORED_TARGETS}.' )

        # lib & pred are network level : one fixed library. Each Node holds
        # its own copy of Parameters, so write to every node.
        for nodeName in nodeList :
            node = graph.nodes[ nodeName ][ 'Node' ]
            nodeParameters = node.Parameters

            if ( nodeParameters.lib.split() or
                 nodeParameters.pred.split() ) and \
               ( nodeParameters.lib.split()  != libStr.split() or
                 nodeParameters.pred.split() != predStr.split() ) :
                messages.append( f'Node {nodeName} : node.cfg lib/pred '
                                 f'ignored ( {nodeParameters.lib} / '
                                 f'{nodeParameters.pred} ), using '
                                 f'lib {libStr}, pred {predStr}' )

            nodeParameters.lib  = libStr
            nodeParameters.pred = predStr

        parameters.lib  = libStr
        parameters.pred = predStr

        edges, lines = LongestPathLines( graph, target, hMax )
        messages    += lines

        # Kernel path per node, else pyEDM with the reason
        for nodeName in nodeList :
            node = graph.nodes[ nodeName ][ 'Node' ]
            node.KernelLib = None

            if parameters.kernel :
                node.KernelSetup()
            else :
                node.KernelReason = 'kernel disabled'

            if node.KernelLib is None :
                messages.append( f'Node {nodeName} : pyEDM path '
                                 f'( {node.KernelReason} )' )

        self.InitMessages     = messages
        self.LongestPathEdges = edges

        if not quiet :
            for message in messages :
                print( message, flush = True )

        # Free-run loop. Same flat step as Generate() : every node reads
        # the previous step's output row.
        dataColumns = network.dataColumns
        colPos      = { name : i for i, name in enumerate( dataColumns ) }
        nodePos     = [ colPos[ name ] for name in nodeList ]
        nodes       = [ graph.nodes[ name ][ 'Node' ] for name in nodeList ]
        preds       = { h : full( ( P1 - tStart[ h ] + 1, len( nodeList ) ),
                                  nan ) for h in hList }

        for origin in range( L1, P1 - hMin + 1 ) :
            for node in nodes :
                node.SetOrigin( origin )

            lastDataOut = None

            for step in range( 1, min( hMax, P1 - origin ) + 1 ) :
                row = full( len( dataColumns ), nan )

                for node in nodes :
                    row[ colPos[ node.name ] ] = \
                        node.GenerateFixedHorizon( lastDataOut )

                lastDataOut = DataFrame( [ row ], columns = dataColumns )
                t           = origin + step

                if step in preds and t >= tStart[ step ] :
                    preds[ step ][ t - tStart[ step ] ] = row[ nodePos ]

        # Predictions frames and scores
        timeName    = network.timeColumnName
        predictions = {}
        scoreRows   = []

        for h in hList :
            rows  = arange( tStart[ h ] - 1, P1 )
            frame = DataFrame( preds[ h ], columns = nodeList, index = rows )
            frame.insert( 0, timeName,
                          data[ timeName ].iloc[ rows ].to_numpy() )
            predictions[ h ] = frame

            for nodeName in nodeList :
                obs = data[ nodeName ].to_numpy()[ rows ]
                err = ComputeError( obs, frame[ nodeName ].to_numpy() )
                scoreRows.append( { 'node' : nodeName, 'horizon' : h,
                                    'n' : len( rows ),
                                    'RMSE' : err[ 'RMSE' ],
                                    'rho'  : err[ 'rho'  ] } )

        scores = DataFrame( scoreRows )

        self.FixedHorizon = { 'predictions' : predictions, 'scores' : scores,
                              'horizons' : hList, 'lib' : ( L0, L1 ),
                              'pred' : ( P0, P1 ) }

        return predictions, scores

    #-------------------------------------------------------------------
    def Output( self ):
        '''Write the DataOut file, then plot if requested.'''

        parameters = self.Parameters
        fmt        = "%." + str( parameters.round ) + "f"

        # Write the DataOut file, in outPath. An absolute dataOutFile is
        # used as is ( Path / absolute path is the absolute path ).
        if len( parameters.dataOutFile ) and \
           not parameters.dataOutFile.isspace():
            outFile = str( Path( parameters.outPath ) /
                           parameters.dataOutFile )
            if '.csv' in outFile[-4:] :
                self.DataOut.to_csv( outFile, float_format = fmt,
                                     index = False )
            elif '.feather' in outFile[-8:] :
                self.DataOut.to_feather( outFile )
            else :
                print( 'GMN.Output(): Unrecognized data out file format' )

        if self.args.DEBUG :
            print( "GMN.Output() DataOut:" )
            print( self.DataOut, flush = True )

        # Plot
        if self.Parameters.showPlot or len( self.Parameters.plotFile ):
            self.Plot()
