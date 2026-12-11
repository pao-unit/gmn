'''ParameterTable : the one place that defines every GMN parameter.

Every parameter is one entry in PARAMETERS below. Three modules are driven
from it, so none of them lists parameters themselves :

    Parameters.py    each entry becomes an attribute of Parameters,
                     set to its default.
    ConfigParser.py  each entry becomes a config file key : ConfigMap,
                     the section, key, attribute and type read by
                     ReadConfig(), and the attributes ApplyArgs() lets a
                     command line flag override.
    CLI_Parser.py    each entry becomes a command line flag --attribute
                     ( plus an optional short flag ) shown in -h, in the
                     group named by its section.

PARAMETERS is { section : { attribute : dict( fields ) } }. The section
is the config file [section] and the -h group ; the attribute is the
Parameters attribute name and the long command line flag ( camelCase ).
Order in this file is the order in -h.

Fields
    default  the default, used by Parameters() when neither the config
             file nor a command line flag gives a value. Required.
    type     str, int, float, bool or list. Required.
    help     one line of help text for -h. Required.
    short    short command line flag, e.g. '-E'. Omit for none. For a bool
             the short flag is on the flag that changes the default :
             --noKernel -nK when the default is True, --showPlot -Ps when
             it is False.
    key      config file key when it differs from the attribute name,
             e.g. attribute networkFile is config key file. Omit if equal.
    choices  allowed values, for -h and the parser.
    items    for a list : the type of each element, str, int or float.
             Omit for int. A list is written in a config file as
             space separated values, e.g. figureSize = 8 5.
    count    for a list : the exact number of elements the command line
             flag takes. Omit for any number.
    cli      False : no command line flag in any app ( a config file key
             only, e.g. one reserved for future use ). Omit for a flag.
    apps     the apps that have a command line flag for this parameter,
             a tuple of names in APPS. Omit for all apps. List only the
             apps that use the parameter, so each app's -h shows just its
             own parameters, e.g. apps = NOT_COMPARE for a parameter
             CompareNetworks does not read.

Apps ( APPS ) : run is Run.py, runNoConfig is RunNoConfig.py, runDir is
RunDir.py, compare is CompareNetworks.py and writeConfigs is
WriteConfigs.py. CLI_Parser.py builds
one parser for each, from the entries whose apps include it. The config
file keys ( ConfigMap ) and Parameters() are the same for every app.

Command line merge : a flag that is not given is None and changes nothing,
so precedence is Parameters default, then the config file, then a flag
( ConfigParser.ApplyArgs ). A bool has two flags, --x ( True ) and --noX
( False ), so the command line can turn off what a config file turned on.

To add a parameter : add one entry in the right section. That defines the
Parameters attribute and default, the config key, the command line flag
and its -h line. Nothing else needs editing to define it. What is not
automatic :
    - code that uses the value ( Node, Generate ... ) is yours to write.
    - a type other than the five above, or a list item type other than
      str, int or float, needs support in ConfigParser.py ( Getters ) and
      CLI_Parser.py.
    - documentation : doc/docs/parameters.md and example config files are
      written by hand.
    - Network level parameters ( backend, kernel, cores, chunks, kdWorkers,
      maxNodes ) are not consulted from a node.cfg : that rule is in the
      code, not in this table.
    - options that are not parameters ( -i, -v, --networks ... ) are in
      the CLI_Parser.py CLI_OPTIONS table, with the same apps field.

Validated when this module is imported : see _Validate().
'''

# The apps that build a parser from this table ( ParseCmdLine app )
APPS = ( 'run', 'runNoConfig', 'runDir', 'compare', 'writeConfigs' )

# Shorthands for the apps field, so an entry reads apps = NOT_COMPARE
NOT_COMPARE      = ( 'run', 'runNoConfig', 'runDir', 'writeConfigs' )
NOT_WRITECONFIGS = ( 'run', 'runNoConfig', 'runDir', 'compare' )

PARAMETERS = {

    'GMN' : {
        'mode'             : dict( default = 'generate', type = str,
                                   short = '-md',
                                   apps = NOT_COMPARE,
                                   help = 'generate, forecast or '
                                          'genfixedhorizon' ),
        'predictionStart'  : dict( default = 0, type = int, short = '-pS',
                                   apps = NOT_COMPARE,
                                   help = 'generate: first row generated ( '
                                          'end of the library )' ),
        'predictionLength' : dict( default = 10, type = int, short = '-pL',
                                   apps = NOT_COMPARE,
                                   help = 'generate: number of steps' ),
        'backend'          : dict( default = 'serial', type = str,
                                   choices = [ 'parallel', 'serial' ],
                                   short = '-b',
                                   apps = NOT_COMPARE,
                                   help = 'node dispatch ; parallel is '
                                          'available but not beneficial '
                                          'for the kernel at typical '
                                          'per-node costs' ),
        'kernel'           : dict( default = True, type = bool, short = '-nK',
                                   help = 'float32 kernel for eligible '
                                          'default-path nodes ; --noKernel '
                                          'uses the pyEDM node functions '
                                          'for all nodes' ),
    },

    'I/O' : {
        'outPath'          : dict( default = './', type = str, short = '-op',
                                   apps = NOT_COMPARE,
                                   help = 'output file path' ),
        'dataOutFile'      : dict( default = '', type = str, short = '-o',
                                   apps = NOT_COMPARE,
                                   help = 'DataOut file in outPath, .csv '
                                          'or .feather' ),
        'round'            : dict( default = 6, type = int, short = '-r',
                                   apps = NOT_COMPARE,
                                   help = 'DataOut .csv decimal places' ),
        'showPlot'         : dict( default = False, type = bool, short = '-P',
                                   apps = NOT_COMPARE,
                                   help = 'show the plot' ),
        'plotType'         : dict( default = 'state', type = str,
                                   short = '-PT',
                                   apps = NOT_COMPARE,
                                   help = 'plot type : time or state' ),
        'plotColumns'      : dict( default = [], type = list, items = str,
                                   short = '-C',
                                   apps = NOT_COMPARE,
                                   help = 'columns to plot ( unset : the '
                                          'target node )' ),
        'plotFile'         : dict( default = '', type = str, short = '-F',
                                   help = 'plot file in outPath' ),
        'figureSize'       : dict( default = [ 8.0, 8.0 ], type = list,
                                   items = float, count = 2, short = '-fs',
                                   apps = NOT_COMPARE,
                                   help = 'plot figure size, inches' ),
    },

    'Multiprocessing' : {
        'cores'            : dict( default = 4, type = int, short = '-c',
                                   apps = NOT_COMPARE,
                                   help = 'compute threads' ),
        'chunks'           : dict( default = None, type = int, short = '-ch',
                                   apps = NOT_COMPARE,
                                   help = 'node dispatch chunks per step ( '
                                          'unset : 4 x cores )' ),
        'kdWorkers'        : dict( default = None, type = int, short = '-kw',
                                   help = 'scipy KDTree.query workers per '
                                          'node ( unset : derived from '
                                          'backend )' ),
    },

    'Network' : {
        'networkName'      : dict( key = 'name', default = '', type = str,
                                   short = '-nn', cli = False,
                                   help = 'network name' ),
        'targetNode'       : dict( default = '', type = str, short = '-tn',
                                   help = 'target node' ),
        'networkFile'      : dict( key = 'file', default = '', type = str,
                                   short = '-nf',
                                   apps = NOT_COMPARE,
                                   help = 'network file' ),
        'networkData'      : dict( key = 'data', default = '', type = str,
                                   short = '-nd',
                                   help = 'network data file' ),
        'maxNodes'         : dict( default = None, type = int, short = '-mn',
                                   help = 'use only the first maxNodes '
                                          'nodes of the network ( plus '
                                          'targetNode if needed ) ; unset '
                                          ': all' ),
    },

    'Node' : {
        'nodeInfo'         : dict( key = 'info', default = '', type = str,
                                   cli = False,
                                   help = 'node description' ),
        'function'         : dict( default = 'Simplex', type = str,
                                   short = '-fn',
                                   help = 'node function' ),
        'nodeData'         : dict( key = 'data', default = '', type = str,
                                   cli = False,
                                   help = 'node data file ( node.cfg )' ),
        'nodeConfigPath'   : dict( key = 'configPath', default = '',
                                   type = str,
                                   help = 'directory of node.cfg files' ),
    },

    'EDM' : {
        'lib'              : dict( default = '', type = str, short = '-l',
                                   help = 'library rows "start end"' ),
        'pred'             : dict( default = '', type = str, short = '-p',
                                   help = 'prediction rows "start end"' ),
        'E'                : dict( default = 3, type = int, short = '-E',
                                   apps = NOT_WRITECONFIGS,
                                   help = 'embedding dimension' ),
        'Tp'               : dict( default = 1, type = int, short = '-Tp',
                                   help = 'prediction interval' ),
        'knn'              : dict( default = 0, type = int, short = '-k',
                                   help = 'nearest neighbors ( 0 : default '
                                          ')' ),
        'tau'              : dict( default = -1, type = int, short = '-tau',
                                   apps = NOT_WRITECONFIGS,
                                   help = 'time delay' ),
        'theta'            : dict( default = 3.0, type = float,
                                   help = 'S-Map localization' ),
        'exclusionRadius'  : dict( default = 0, type = int, short = '-xr',
                                   help = 'exclusion radius' ),
        'columns'          : dict( default = '', type = str,
                                   help = 'node input columns ( unset : '
                                          'predecessors + the node )' ),
        'target'           : dict( default = '', type = str,
                                   help = 'node target ( unset : the node '
                                          ')' ),
        'solver'           : dict( default = '', type = str,
                                   help = 'S-Map solver' ),
        'embedded'         : dict( default = False, type = bool,
                                   help = 'node input is multivariate with '
                                          'no time delays' ),
        'validLib'         : dict( default = [], type = list, short = '-vL',
                                   help = 'valid library rows' ),
        'generateSteps'    : dict( default = 0, type = int,
                                   help = 'EDM generateSteps' ),
        'libSizes'         : dict( default = '', type = str, cli = False,
                                   help = 'EDM libSizes' ),
        'sample'           : dict( default = 0, type = int, cli = False,
                                   help = 'EDM sample' ),
        'random'           : dict( default = False, type = bool, cli = False,
                                   help = 'EDM random' ),
        'includeData'      : dict( default = False, type = bool, cli = False,
                                   help = 'EDM includeData' ),
        'seed'             : dict( default = 0, type = int, cli = False,
                                   help = 'EDM seed' ),
    },

    'Scale' : {
        'factor'           : dict( default = 1.0, type = float, short = '-fc',
                                   apps = NOT_COMPARE,
                                   help = 'output scale factor' ),
        'offset'           : dict( default = 0.0, type = float, short = '-os',
                                   cli = False,
                                   help = 'output offset' ),
    },
}

#------------------------------------------------------------------
def _Validate( table ):
    '''Raise ValueError naming the parameter if the table is malformed :
       unknown or missing fields, duplicate attributes, config keys or
       short flags, or a default that does not match its type. Runs at
       import so a typo in an entry fails here, not later in argparse.'''

    required  = { 'default', 'type', 'help' }
    allowed   = required | { 'short', 'key', 'choices', 'cli', 'items',
                             'count', 'apps' }
    itemTypes = { str : ( str, ), int : ( int, ), float : ( int, float ) }
    pyTypes   = { str : ( str, ), int : ( int, ), float : ( int, float ),
                  bool : ( bool, ), list : ( list, ) }
    attributes, keys, shorts = set(), set(), set()

    for section, rows in table.items() :
        for attribute, row in rows.items() :
            name = f'PARAMETERS[ {section} ][ {attribute} ]'

            if set( row ) - allowed :
                raise ValueError( name + ' unknown field ' +
                                  ' '.join( sorted( set( row ) - allowed ) ) )
            if required - set( row ) :
                raise ValueError( name + ' missing field ' +
                                  ' '.join( sorted( required - set( row ) ) ) )
            if set( row.get( 'apps', () ) ) - set( APPS ) :
                raise ValueError( name + ' unknown app ' + ' '.join(
                    sorted( set( row[ 'apps' ] ) - set( APPS ) ) ) )
            if row[ 'type' ] not in pyTypes :
                raise ValueError( name + ' type must be str int float bool '
                                  'or list' )

            # None is a real default only for the unset-means-derive ones
            if row[ 'default' ] is not None and \
               not isinstance( row[ 'default' ], pyTypes[ row[ 'type' ] ] ) :
                raise ValueError( name + ' default does not match its type' )

            # items and count are for a list : elements of the item type
            if row[ 'type' ] is not list and ( 'items' in row or
                                               'count' in row ) :
                raise ValueError( name + ' items and count are for a list' )

            if row[ 'type' ] is list :
                items = row.get( 'items', int )
                if items not in itemTypes :
                    raise ValueError( name + ' items must be str int or '
                                      'float' )
                if not all( isinstance( x, itemTypes[ items ] )
                            for x in row[ 'default' ] ) :
                    raise ValueError( name + ' default elements do not '
                                      'match items' )
                if 'count' in row and len( row[ 'default' ] ) not in \
                   ( 0, row[ 'count' ] ) :
                    raise ValueError( name + ' default length is not count' )

            config = ( section, row.get( 'key', attribute ) )
            for seen, item, what in ( ( attributes, attribute, 'attribute' ),
                                      ( keys, config, 'config key' ),
                                      ( shorts, row.get( 'short' ),
                                        'short flag' ) ) :
                if item is None :
                    continue
                if item in seen :
                    raise ValueError( name + ' duplicate ' + what + ' ' +
                                      str( item ) )
                seen.add( item )

_Validate( PARAMETERS )
