# Python distribution modules
from argparse import ArgumentParser

#--------------------------------------------------------------
#--------------------------------------------------------------
def ParseCmdLine( argv = None, noConfig = False ):
    '''GMN CLI parser. noConfig adds the Parameters normally specified in
       a config file, for RunNoConfig.py.'''

    parser = ArgumentParser( description = 'GMN' )

    parser.add_argument('-i', '--configFile',
                        dest    = 'configFile', type = str, 
                        action  = 'store',
                        default = None,
                        help    = 'Input config file.')

    parser.add_argument('-d', '--configDir',
                        dest    = 'configDir', type = str, 
                        action  = 'store',
                        default = None,
                        help    = 'Directory of input config files.')

    parser.add_argument('-o', '--outputFile',
                        dest    = 'outputFile', type = str, 
                        action  = 'store',
                        default = None,
                        help    = 'Output file.')

    parser.add_argument('-r', '--round',
                        dest    = 'round', type = int, 
                        action  = 'store',
                        default = 6,
                        help    = 'DataOut output file precision.')

    parser.add_argument('-c', '--cores',
                        dest    = 'cores', type = int, 
                        action  = 'store',
                        default = None,
                        help    = 'Compute threads ( default Parameters.'
                                  'cores = 4 ).')

    parser.add_argument('-b', '--backend',
                        dest    = 'backend', type = str,
                        action  = 'store',
                        default = None,
                        choices = [ 'parallel', 'serial' ],
                        help    = 'Node dispatch: serial (default). '
                                  'parallel flat thread pool is available '
                                  'but not beneficial for the kernel at '
                                  'typical per-node costs.')

    parser.add_argument('-ch', '--chunks',
                        dest    = 'chunks', type = int,
                        action  = 'store',
                        default = None,
                        help    = 'Override dispatch chunk count '
                                  '(default 4 x cores).')

    parser.add_argument('-kw', '--kdworkers',
                        dest    = 'kdWorkers', type = int,
                        action  = 'store',
                        default = None,
                        help    = 'Override scipy KDTree.query workers per '
                                  'node (default: serial -1, parallel 1).')

    parser.add_argument('-nK', '--noKernel',
                        dest    = 'kernel',
                        action  = 'store_const', const = False,
                        default = None,
                        help    = 'Disable the float32 kernel: use the pyEDM '
                                  'node functions for all nodes. Default is '
                                  'the kernel for eligible default-path '
                                  'nodes ( pyEDM is used automatically where '
                                  'required ).')

    parser.add_argument('-mn', '--maxNodes',
                        dest    = 'maxNodes', type = int,
                        action  = 'store',
                        default = None,
                        help    = 'Use only the first maxNodes nodes of the '
                                  'network ( plus targetNode if needed ).')

    parser.add_argument('-t', '--threads',
                        dest    = 'threads', type = int,
                        action  = 'store',
                        default = 2,
                        help    = 'OpenMP threads (kedm).')

    parser.add_argument('-P', '--Plot',
                        dest    = 'Plot',
                        action  = 'store_true',
                        default = False,
                        help    = 'Plot.')

    parser.add_argument('-S', '--StatePlot',
                        dest   = 'StatePlot',
                        action = 'store_true', default = False,
                        help   = 'State-space Plot.')

    parser.add_argument('-C', '--PlotColumns', nargs = '+',
                        dest    = 'plotColumns', type = str, 
                        action  = 'store',
                        default = [],
                        help    = 'Plot columns.')
    
    parser.add_argument('-fs', '--FigureSize', nargs = 2,
                        dest    = 'FigureSize', type = float,
                        action  = 'store',
                        default = [8,8], # inches
                        help    = 'Figure Size.')

    parser.add_argument('-F', '--PlotFile',
                        dest   = 'PlotFile',
                        action = 'store', default = None,
                        help   = 'Write plot to PlotFile.')

    parser.add_argument('-v', '--verbose',
                        dest   = 'verbose', # type = bool, 
                        action = 'store_true', default = False )

    parser.add_argument('-D', '--DEBUG',
                        dest   = 'DEBUG', # type = bool, 
                        action = 'store_true', default = False )

    # Parameters normally read from a config file : no config file run
    if noConfig :
        _AddConfigArguments( parser )

    args = parser.parse_args( argv ) # if argv is None : default = sys.argv[1:]

    return args

#--------------------------------------------------------------
#--------------------------------------------------------------
def _AddConfigArguments( parser ):
    '''Arguments for Parameters normally specified in a config file.
       Used only when running without a config file ( RunNoConfig.py ).'''

    parser.add_argument('-md', '--mode',
                        dest    = 'mode',  type = str,
                        action  = 'store', default = 'generate',
                        help    = 'GMN mode: generate or forecast')

    parser.add_argument('-pS', '--predictionStart',
                        dest    = 'predictionStart', type = int,
                        action  = 'store',           default = 0,
                        help    = 'predictionStart of generative mode.')

    parser.add_argument('-pL', '--predictionLength',
                        dest    = 'predictionLength', type = int,
                        action  = 'store',            default = 10,
                        help    = 'number of steps to generate')

    parser.add_argument('-op', '--outPath',
                        dest    = 'outPath', type = str,
                        action  = 'store',   default = './',
                        help    = 'output file path')

    parser.add_argument('-do', '--dataOutFile',
                        dest    = 'dataOutFile', type = str,
                        action  = 'store',      default = '',
                        help    = 'DataOut file')

    parser.add_argument('-Ps', '--showPlot',
                        dest    = 'showPlot',
                        action  = 'store_true', default = False,
                        help    = 'show plot')

    parser.add_argument('-PT', '--plotType',
                        dest    = 'plotType', type = str,
                        action  = 'store',    default = 'state',
                        help    = 'plot type: time or state')

    parser.add_argument('-PF', '--plotFile',
                        dest    = 'plotFile', type = str,
                        action  = 'store', default = '',
                        help    = 'plot file name')

    parser.add_argument('-nn', '--networkName',
                        dest    = 'networkName', type = str,
                        action  = 'store',       default = '',
                        help    = 'networkName')

    parser.add_argument('-tn', '--targetNode', required = True,
                        dest    = 'targetNode', type = str,
                        action  = 'store',      default = '',
                        help    = 'target Node')

    parser.add_argument('-nf', '--networkFile', required = True,
                        dest    = 'networkFile', type = str,
                        action  = 'store', default = '',
                        help    = 'network File')

    parser.add_argument('-nd', '--networkData', required = True,
                        dest    = 'networkData', type = str,
                        action  = 'store', default = '',
                        help    = 'network Data file')

    parser.add_argument('-fn', '--function',
                        dest    = 'function', type = str,
                        action  = 'store',    default = 'Simplex',
                        help    = 'node function')

    parser.add_argument('-l', '--lib',
                        dest    = 'lib',      type = str,
                        action  = 'store', default = '',
                        help    = 'lib')

    parser.add_argument('-p', '--pred',
                        dest    = 'pred',      type = str,
                        action  = 'store', default = '',
                        help    = 'pred')

    parser.add_argument('-E', '--E',
                        dest    = 'E',     type = int,
                        action  = 'store', default = 3,
                        help    = 'time delay embedding dimension.')

    parser.add_argument('-Tp', '--Tp',
                        dest    = 'Tp',    type = int,
                        action  = 'store', default = 1,
                        help    = 'Prediction interval')

    parser.add_argument('-k', '--knn',
                        dest    = 'knn',   type = int,
                        action  = 'store', default = 0,
                        help    = 'knn')

    parser.add_argument('-tau', '--tau',
                        dest    = 'tau',   type = int,
                        action  = 'store', default = -1,
                        help    = 'tau')

    parser.add_argument('-xr', '--exclusionRadius',
                        dest    = 'exclusionRadius', type = int,
                        action  = 'store',           default = 0,
                        help    = 'exclusion Radius')

    parser.add_argument('-vL', '--validLib', nargs = '*',
                        dest    = 'validLib', type = int,
                        action  = 'store',    default = [],
                        help    = 'validLib')

    parser.add_argument('-fc', '--factor',
                        dest    = 'factor', type = float,
                        action  = 'store',  default = 1.0,
                        help    = 'factor')

    parser.add_argument('-os', '--offset',
                        dest    = 'offset', type = float,
                        action  = 'store',  default = 0.,
                        help    = 'offset')
