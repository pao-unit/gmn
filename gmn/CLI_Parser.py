'''CLI_Parser : the one place that defines every GMN command line option.

Two sources, one parser ( ParseCmdLine ), listed in -h in this order :

1. Parameter flags, one per entry of ParameterTable.PARAMETERS
   ( gmn/ParameterTable.py ) : --attribute, its short flag, type, choices
   and help come from the entry. They are grouped by the config file
   section, in table order. To add a parameter flag, add a parameter entry
   there ; nothing changes here.

2. CLI-only options, the CLI_OPTIONS table below : options that are not
   Parameters ( config file, run output and plotting, diagnostics, the
   CompareNetworks arguments ). To add one, add a row to CLI_OPTIONS.

Defaults : a parameter flag that is not given is None, so it changes
nothing ; the real default is in ParameterTable and -h shows it. The
precedence is Parameters default, then the config file, then a flag
( ConfigParser.ApplyArgs ). A bool parameter has two flags, --x ( True )
and --noX ( False ).

ParseCmdLine( argv, noConfig, compare ) :
    noConfig : no config file run ( RunNoConfig.py ) : --targetNode,
               --networkFile and --networkData are required.
    compare  : CompareNetworks.py : adds the Compare options, drops the
               flags in COMPARE_EXCLUDED, and needs either -i or
               --targetNode and --networkData.
    writeConfigs : WriteConfigs.py : adds the WriteConfigs options ( the
               E and tau lists, baseFileStr ) and drops the scalar --E
               and --tau flags.
    defaults : { attribute : value } shown in -h in place of the
               ParameterTable defaults, for an app that applies its own
               ( WriteConfigs.py ). Display only : the flags stay None
               when not given.
'''

# Python distribution modules
from argparse import ArgumentParser

# Local modules
from .Common         import GRAPH_LAYOUTS, PLOT_LIMIT
from .ParameterTable import PARAMETERS

# CLI-only options : { group : { '--long' : dict( short, dest, + the
# add_argument keywords ) } }. The group is 'Configuration', a PARAMETERS
# section, 'Compare' ( only with compare ) or 'Diagnostics'. short and
# dest are optional ; dest defaults to the long name without '--'. The
# default is added to the help text.
CLI_OPTIONS = {

    'Configuration' : {
        '--configFile'    : dict( short = '-i', type = str, default = None,
                                  help = 'input config file' ),
        '--configDir'     : dict( short = '-d', type = str, default = None,
                                  help = 'directory of input config files' ),
    },

    # Shorthand for --plotType state --showPlot, see ParseCmdLine
    'I/O' : {
        '--statePlot'     : dict( short = '-S', action = 'store_true',
                                  default = False,
                                  help = 'show the state-space plot ( '
                                         '--plotType state --showPlot )' ),
    },

    'Multiprocessing' : {
        '--threads'       : dict( short = '-t', type = int, default = 2,
                                  help = 'OpenMP threads ( kedm )' ),
    },

    # CompareNetworks.py ( ParseCmdLine compare = True )
    'Compare' : {
        '--reportFile'    : dict( short = '-o', type = str, default = None,
                                  help = 'also write the text report to '
                                         'this file' ),
        '--plotPredictions' : dict( short = '-P', action = 'store_true',
                                  default = False,
                                  help = 'plot the predictions' ),
        '--networks'      : dict( short = '-NW', nargs = '+', type = str,
                                  required = True,
                                  help = 'network .pkl files to compare' ),
        '--horizons'      : dict( nargs = '+', type = int, default = [ 2 ],
                                  help = 'horizons, each >= 2' ),
        '--plotMetrics'   : dict( short = '-M', action = 'store_true',
                                  default = False,
                                  help = 'plot RMSE and rho of the target' ),
        '--plotGraphs'    : dict( short = '-G', action = 'store_true',
                                  default = False,
                                  help = 'plot the networkx graph of each '
                                         'network' ),
        '--layout'        : dict( type = str, default = 'spring',
                                  choices = list( GRAPH_LAYOUTS ),
                                  help = 'networkx layout for --plotGraphs' ),
        '--noLabels'      : dict( action = 'store_true', default = False,
                                  help = 'no node labels in the graph plot' ),
        '--plotLimit'     : dict( short = '-L', type = int,
                                  default = PLOT_LIMIT,
                                  help = 'maximum networks in the '
                                         'prediction and graph plots, '
                                         'first in --networks order '
                                         '( 0 : no limit )' ),
    },

    # WriteConfigs.py ( ParseCmdLine writeConfigs = True ) : one config file
    # is written for each E and tau
    'WriteConfigs' : {
        '--E'             : dict( short = '-E', nargs = '+', type = int,
                                  default = [ 5, 6, 7, 8 ],
                                  help = 'list of E' ),
        '--tau'           : dict( short = '-tau', nargs = '+', type = int,
                                  default = [ -1, -2, -3 ],
                                  help = 'list of tau' ),
        '--baseFileStr'   : dict( short = '-BF', type = str,
                                  default = 'ABCD_EX_tau-Y_TpZ',
                                  help = 'base file name of the config, '
                                         '.csv and .png files : EX, tau-Y '
                                         'and TpZ are replaced' ),
    },

    'Diagnostics' : {
        '--verbose'       : dict( short = '-v', action = 'store_true',
                                  default = False, help = 'status messages' ),
        '--DEBUG'         : dict( short = '-D', action = 'store_true',
                                  default = False, help = 'debug messages' ),
    },
}

# Parameters CompareNetworks has no use for ( no generate run, data output
# or Parameters plot ; the networks are --networks ) : no flag for them
# with compare, so none is silently ignored. The names are Parameters
# attributes, or the dest of a CLI-only option ( --statePlot sets plotType ).
# With compare, -F --plotFile is the base name of the plot files, -P is
# --plotPredictions and -o is --reportFile.
COMPARE_EXCLUDED = ( 'predictionStart', 'predictionLength', 'outPath',
                     'dataOutFile', 'round', 'showPlot', 'plotType',
                     'plotColumns', 'figureSize', 'networkName',
                     'networkFile' )

# Parameters WriteConfigs.py takes as lists ( one file per value ) : the
# scalar flags are replaced by the WriteConfigs --E and --tau.
WRITECONFIGS_EXCLUDED = ( 'E', 'tau' )

# Titles of the groups that are not a PARAMETERS section
GROUP_TITLES = { 'Configuration' : 'Configuration file',
                 'Compare'       : 'CompareNetworks',
                 'WriteConfigs'  : 'WriteConfigs',
                 'Diagnostics'   : 'Diagnostics' }

#--------------------------------------------------------------
#--------------------------------------------------------------
def ParseCmdLine( argv = None, noConfig = False, compare = False,
                  writeConfigs = False, defaults = None ):
    '''GMN CLI parser : the parameter flags from ParameterTable and the
       CLI_OPTIONS table. See the module docstring.

       noConfig : RunNoConfig.py, no config file : --targetNode,
                  --networkFile and --networkData are required.
       compare  : CompareNetworks.py : adds the Compare options and
                  drops COMPARE_EXCLUDED ; needs -i, or --targetNode
                  and --networkData.
       writeConfigs, defaults : WriteConfigs.py, see the module docstring.'''

    parser = ArgumentParser( description = 'GMN' )

    # Groups in -h order : config file, then one per PARAMETERS section
    # ( table order ), then Compare and Diagnostics
    order  = [ 'Configuration' ] + list( PARAMETERS )
    order += [ 'Compare' ] if compare else []
    order += [ 'WriteConfigs' ] if writeConfigs else []
    order += [ 'Diagnostics' ]
    groups = { name : parser.add_argument_group( _GroupTitle( name ) )
               for name in order }

    # Flags left out for this app, by Parameters attribute or option dest
    excluded = COMPARE_EXCLUDED if compare else \
               WRITECONFIGS_EXCLUDED if writeConfigs else ()
    defaults = defaults or {}

    # Parameter flags, from ParameterTable
    for section, rows in PARAMETERS.items() :
        for attribute, row in rows.items() :
            if row.get( 'cli', True ) and attribute not in excluded :
                _AddParameterFlags( groups[ section ], attribute, row,
                                    defaults.get( attribute,
                                                  row[ 'default' ] ) )

    # CLI-only options
    for name, rows in CLI_OPTIONS.items() :
        if ( name == 'Compare' and not compare ) or \
           ( name == 'WriteConfigs' and not writeConfigs ) :
            continue
        for option, row in rows.items() :
            dest = row.get( 'dest', option.lstrip( '-' ) )
            if not ( compare and dest in COMPARE_EXCLUDED ) :
                _AddOption( groups[ name ], option, row )

    args = parser.parse_args( argv ) # if argv is None : default = sys.argv[1:]

    # --statePlot is shorthand for --plotType state --showPlot
    if getattr( args, 'statePlot', False ) :
        args.plotType = 'state'
        args.showPlot = True

    # Required values when there is no config file to supply them
    if noConfig :
        _Require( parser, args, ( 'targetNode', 'networkFile',
                                  'networkData' ) )

    if compare and not args.configFile :
        _Require( parser, args, ( 'targetNode', 'networkData' ) )

        # CompareNetworks only runs genfixedhorizon
        if args.mode is None :
            args.mode = 'genfixedhorizon'

    return args

#--------------------------------------------------------------
def _GroupTitle( name ):
    '''-h title of a group : the config file section for a parameter
       group, else the name in GROUP_TITLES.'''

    if name in GROUP_TITLES :
        return GROUP_TITLES[ name ]

    return f'{name}  ( config file [{name}] )'

#--------------------------------------------------------------
def _HelpDefault( text, default ):
    '''help text with the default appended. % is doubled : argparse
       formats help text with %.'''

    if default is not None and default is not False and default != [] :
        text += f' ( default {default!r} )'

    return text.replace( '%', '%%' )

#--------------------------------------------------------------
def _AddOption( group, option, row ):
    '''Add one CLI_OPTIONS row to group.'''

    names  = [ row[ 'short' ] ] if 'short' in row else []
    names += [ option ]
    kwargs = { k : v for k, v in row.items() if k != 'short' }
    kwargs[ 'help' ] = _HelpDefault( row[ 'help' ], row.get( 'default' ) )

    group.add_argument( *names, **kwargs )

#--------------------------------------------------------------
def _AddParameterFlags( group, attribute, row, default ):
    '''Add the flag(s) of one PARAMETERS entry to group. The argparse
       default is None ( not given ) ; default is only shown in the help
       text : the table default, or an app's own ( ParseCmdLine
       defaults ).'''

    short   = row.get( 'short' )
    text    = row[ 'help' ]

    # bool : --x sets True, --noX sets False, one destination. The short
    # flag is on the one that changes the default.
    if row[ 'type' ] is bool :
        negative = 'no' + attribute[ 0 ].upper() + attribute[ 1: ]
        for flag, value in ( ( attribute, True ), ( negative, False ) ) :
            names = [ '--' + flag ]
            if short and value != default :
                names.insert( 0, short )

            helpText = text if value else f'turn off --{attribute}'
            if value == default :
                helpText += ' ( default )'

            group.add_argument( *names, dest = attribute,
                                action = 'store_const', const = value,
                                default = None,
                                help = helpText.replace( '%', '%%' ) )
        return

    names  = [ short ] if short else []
    names += [ '--' + attribute ]
    kwargs = dict( dest = attribute, default = None,
                   help = _HelpDefault( text, default ) )

    if row[ 'type' ] is list :        # items type, int unless the row says
        kwargs.update( nargs = row.get( 'count', '*' ),
                       type = row.get( 'items', int ) )
    else :
        kwargs[ 'type' ] = row[ 'type' ]

    if 'choices' in row :
        kwargs[ 'choices' ] = row[ 'choices' ]

    group.add_argument( *names, **kwargs )

#--------------------------------------------------------------
def _Require( parser, args, attributes ):
    '''parser.error if any of the parameter flags is not given.'''

    missing = [ '--' + a for a in attributes if getattr( args, a ) is None ]

    if missing :
        parser.error( 'required without a config file : ' +
                      ' '.join( missing ) )
