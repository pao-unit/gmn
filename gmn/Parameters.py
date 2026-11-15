
#---------------------------------------------------------------
#---------------------------------------------------------------
class Parameters:
    '''
    Parameters object for all entities.

    Network has one. Each Node has one.

    If a node.cfg file is found read Parameters and data from it.
    If not found, use Network Parameters and data. See Node.py

    The values assigned here are the defaults for keys omitted from a
    config file : ConfigParser.ReadConfig() overlays only the keys
    present in the file, so a partial config file is valid. Defaults
    are concrete values, not None, since consumers assume the type :
    Plot.plotColumns.split(), Node.target.isspace(), len(dataOutFile).
    The exceptions are chunks, kdWorkers and maxNodes : None is a real
    state there ( unset : derive or use the full network ).

    The Multiprocessing and Network.maxNodes values are Network level :
    Node copies of them are not consulted.
    '''

    def __init__( self ):
        '''Constructor'''

        # GMN
        self.mode             = 'generate'
        self.predictionStart  = 0
        self.predictionLength = 10
        self.backend          = 'serial'
        self.kernel           = True

        # I/O
        self.outPath          = './'
        self.dataOutFile      = ''
        self.showPlot         = False
        self.plotType         = 'state'
        self.plotColumns      = ''
        self.plotFile         = ''

        # Multiprocessing
        self.cores            = 4
        self.chunks           = None  # None : 4 x cores
        self.kdWorkers        = None  # None : derived from backend

        # Network
        self.networkName      = ''
        self.targetNode       = ''
        self.networkFile      = ''
        self.networkData      = ''
        self.maxNodes         = None  # None : full Network.Graph

        # Node
        self.nodeInfo         = ''
        self.function         = 'Simplex'
        self.nodeData         = ''
        self.nodeConfigPath   = ''

        # EDM
        self.lib              = ''
        self.pred             = ''
        self.E                = 3
        self.Tp               = 1
        self.knn              = 0
        self.tau              = -1
        self.theta            = 3.0
        self.exclusionRadius  = 0
        self.columns          = ''
        self.target           = ''
        self.solver           = ''
        self.embedded         = False
        self.validLib         = []
        self.generateSteps    = 0
        self.libSizes         = ''
        self.sample           = 0
        self.random           = False
        self.includeData      = False
        self.seed             = 0

        # Scale
        self.factor           = 1.0
        self.offset           = 0.0

    #-----------------------------------------------------------
    #-----------------------------------------------------------
    def Print( self ):
        print( 'Parameters: ----------------------------------', flush = True )

        # GMN
        print( '\t', 'mode',             self.mode )
        print( '\t', 'predictionStart',  self.predictionStart  )
        print( '\t', 'predictionLength', self.predictionLength )
        print( '\t', 'backend',          self.backend     )
        print( '\t', 'kernel',           self.kernel      )

        # I/O
        print( '\t', 'outPath',          self.outPath     )
        print( '\t', 'dataOutFile',      self.dataOutFile )
        print( '\t', 'showPlot',         self.showPlot    )
        print( '\t', 'plotType',         self.plotType    )
        print( '\t', 'plotColumns',      self.plotColumns )
        print( '\t', 'plotFile',         self.plotFile    )

        # Multiprocessing
        print( '\t', 'cores',            self.cores       )
        print( '\t', 'chunks',           self.chunks      )
        print( '\t', 'kdWorkers',        self.kdWorkers   )

        # Network
        print( '\t', 'networkName', self.networkName )
        print( '\t', 'targetNode',  self.targetNode  )
        print( '\t', 'networkFile', self.networkFile )
        print( '\t', 'networkData', self.networkData )
        print( '\t', 'maxNodes',    self.maxNodes    )

        # Node
        print( '\t', 'nodeInfo',       self.nodeInfo )
        print( '\t', 'nodeData',       self.nodeData )
        print( '\t', 'function',       self.function )
        print( '\t', 'nodeConfigPath', self.nodeConfigPath )

        # EDM
        print( '\t', 'lib',             self.lib   )
        print( '\t', 'pred',            self.pred  )
        print( '\t', 'E',               self.E     )
        print( '\t', 'Tp',              self.Tp    )
        print( '\t', 'knn',             self.knn   )
        print( '\t', 'tau',             self.tau   )
        print( '\t', 'theta',           self.theta )
        print( '\t', 'exclusionRadius', self.exclusionRadius )
        print( '\t', 'columns',         self.columns  )
        print( '\t', 'target',          self.target   )
        print( '\t', 'solver',          self.solver   )
        print( '\t', 'embedded',        self.embedded )
        print( '\t', 'validLib',        self.validLib )
        print( '\t', 'generateSteps',   self.generateSteps )
        print( '\t', 'libSizes',        self.libSizes )
        print( '\t', 'sample',          self.sample   )
        print( '\t', 'random',          self.random   )
        print( '\t', 'includeData',     self.includeData )
        print( '\t', 'seed',            self.seed )

        print( '\t', 'factor',          self.factor )
        print( '\t', 'offset',          self.offset, flush = True )

    #-----------------------------------------------------------
    #-----------------------------------------------------------
    def KdWorkers( self ):
        '''KDTree.query thread budget : the explicit value, else derived
           from backend so outer and inner parallelism never oversubscribe.
             serial   -> -1 : query uses all cores, node loop is serial
             parallel ->  1 : outer thread pool supplies concurrency
        '''

        if self.kdWorkers is not None :
            return self.kdWorkers

        # Derived, never stored : an unset kdWorkers stays unset
        return -1 if self.backend.lower() == 'serial' else 1
