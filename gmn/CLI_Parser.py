'''CLI_Parser : the one place that defines every GMN command line option.

Two sources, one parser for each app ( ParseCmdLine app ), listed in -h in
this order :

1. Parameter flags, one per entry of ParameterTable.PARAMETERS
   ( gmn/ParameterTable.py ) : --attribute, its short flag, type, choices
   and help come from the entry, and its apps field says which apps have
   the flag. They are grouped by the config file section, in table order.
   To add a parameter flag, add a parameter entry there ; nothing changes
   here.

2. CLI-only options, the CLI_OPTIONS table below : options that are not
   Parameters ( config file, plotting and output of an app, diagnostics,
   the CompareNetworks and WriteConfigs arguments ). To add one, add a row
   to CLI_OPTIONS. A row has the same apps field as a parameter.

An app's -h lists only the flags whose apps include it, and no empty group.

Defaults : a parameter flag that is not given is None, so it changes
nothing ; the real default is in ParameterTable and -h shows it. The
precedence is Parameters default, then the config file, then a flag
( ConfigParser.ApplyArgs ). A bool parameter has two flags, --x ( True )
and --noX ( False ).

ParseCmdLine( argv, app, defaults ) :
    app      : one of ParameterTable.APPS : run ( Run.py ), runNoConfig
               ( RunNoConfig.py : no config file, --targetNode,
               --networkFile and --networkData are required ), runDir
               ( RunDir.py ), compare ( CompareNetworks.py ) or
               writeConfigs ( WriteConfigs.py ).
    defaults : { attribute : value } shown in -h in place of the
               ParameterTable defaults, for an app that applies its own
               ( WriteConfigs.py ). Display only : the flags stay None
               when not given.
    With compare, either -i or --targetNode and --networkData is needed.
'''

# Python distribution modules
from argparse import ArgumentParser

# Local modules
from .Common         import GRAPH_LAYOUTS, PLOT_LIMIT
from .ParameterTable import PARAMETERS, APPS

# CLI-only options : { group : { '--long' : dict( short, dest, apps, + the
# add_argument keywords ) } }. The group is 'Configuration', a PARAMETERS
# section, 'Compare', 'WriteConfigs' or 'Diagnostics'. short, dest and apps
# are optional ; dest defaults to the long name without '--' and apps to
# all apps ( see ParameterTable.py ). The default is added to the help text,
# or the app's own from ParseCmdLine defaults. A row is checked at import,
# see _ValidateOptions().
CLI_OPTIONS = {

    'Configuration' : {
        '--configFile'    : dict( short = '-i', type = str, default = None,
                                  apps = ( 'run', 'compare' ),
                                  help = 'input config file' ),
        '--configDir'     : dict( short = '-d', type = str, default = None,
                                  apps = ( 'runDir', 'writeConfigs' ),
                                  help = 'directory of input config files ( '
                                         'RunDir ) or of the files written' ),
    },

    # Shorthand for --plotType state --showPlot, see ParseCmdLine
    'I/O' : {
        '--statePlot'     : dict( short = '-S', action = 'store_true',
                                  default = False,
                                  apps = ( 'run', 'runNoConfig', 'runDir' ),
                                  help = 'show the state-space plot ( '
                                         '--plotType state --showPlot )' ),

        # CompareNetworks.py output and plots ( -F --plotFile, a parameter,
        # is the base name of the plot files )
        '--reportFile'    : dict( short = '-o', type = str, default = None,
                                  apps = ( 'compare', ),
                                  help = 'also write the text report to '
                                         'this file' ),
        '--plotPredictions' : dict( short = '-P', action = 'store_true',
                                  default = False, apps = ( 'compare', ),
                                  help = 'plot the predictions' ),
        '--plotMetrics'   : dict( short = '-M', action = 'store_true',
                                  default = False, apps = ( 'compare', ),
                                  help = 'plot RMSE and rho of the target' ),
        '--plotGraphs'    : dict( short = '-G', action = 'store_true',
                                  default = False, apps = ( 'compare', ),
                                  help = 'plot the networkx graph of each '
                                         'network' ),
        '--layout'        : dict( type = str, default = 'spring',
                                  choices = list( GRAPH_LAYOUTS ),
                                  apps = ( 'compare', ),
                                  help = 'networkx layout for --plotGraphs' ),
        '--noLabels'      : dict( action = 'store_true', default = False,
                                  apps = ( 'compare', ),
                                  help = 'no node labels in the graph plot' ),
        '--plotLimit'     : dict( short = '-L', type = int,
                                  default = PLOT_LIMIT, apps = ( 'compare', ),
                                  help = 'maximum networks in the '
                                         'prediction and graph plots, '
                                         'first in --networks order '
                                         '( 0 : no limit )' ),
    },

    'Multiprocessing' : {
        '--threads'       : dict( short = '-t', type = int, default = 2,
                                  apps = ( 'runDir', ),
                                  help = 'OpenMP threads ( kedm )' ),
    },

    'Compare' : {
        '--networks'      : dict( short = '-NW', nargs = '+', type = str,
                                  required = True, apps = ( 'compare', ),
                                  help = 'network .pkl files to compare' ),
        '--horizons'      : dict( nargs = '+', type = int, default = [ 2 ],
                                  apps = ( 'compare', ),
                                  help = 'horizons, each >= 2' ),
    },

    # WriteConfigs.py : one config file is written for each E and tau. The
    # defaults are the app's own ( WriteConfigs.py ), shown through defaults.
    'WriteConfigs' : {
        '--E'             : dict( short = '-E', nargs = '+', type = int,
                                  default = None, apps = ( 'writeConfigs', ),
                                  help = 'list of E' ),
        '--tau'           : dict( short = '-tau', nargs = '+', type = int,
                                  default = None, apps = ( 'writeConfigs', ),
                                  help = 'list of tau' ),
        '--baseFileStr'   : dict( short = '-BF', type = str, default = None,
                                  apps = ( 'writeConfigs', ),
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

# Titles of the groups that are not a PARAMETERS section
GROUP_TITLES = { 'Configuration' : 'Configuration file',
                 'Compare'       : 'CompareNetworks',
                 'WriteConfigs'  : 'WriteConfigs',
                 'Diagnostics'   : 'Diagnostics' }

#--------------------------------------------------------------
#--------------------------------------------------------------
def ParseCmdLine( argv = None, app = 'run', defaults = None ):
    '''GMN CLI parser for one app : the parameter flags from ParameterTable
       and the CLI_OPTIONS rows whose apps include it. See the module
       docstring.

       app      : one of ParameterTable.APPS. runNoConfig has no config
                  file : --targetNode, --networkFile and --networkData
                  are required.
       defaults : { attribute or dest : value } shown in -h in place of
                  the table or row default ( WriteConfigs.py ).'''

    if app not in APPS :
        raise ValueError( f'ParseCmdLine(): unknown app {app} : use '
                          + ' '.join( APPS ) )

    parser   = ArgumentParser( description = 'GMN ' + app )
    defaults = defaults or {}

    # Groups in -h order : config file, one per PARAMETERS section ( table
    # order ), then the app groups and Diagnostics. Each group holds the
    # flags of this app, parameter flags first.
    order   = [ 'Configuration' ] + list( PARAMETERS )
    order  += [ 'Compare', 'WriteConfigs', 'Diagnostics' ]
    pending = { name : [] for name in order }

    for section, rows in PARAMETERS.items() :
        for attribute, row in rows.items() :
            if row.get( 'cli', True ) and app in row.get( 'apps', APPS ) :
                pending[ section ].append(
                    ( _AddParameterFlags, attribute, row,
                      defaults.get( attribute, row[ 'default' ] ) ) )

    for name, rows in CLI_OPTIONS.items() :
        for option, row in rows.items() :
            if app in row.get( 'apps', APPS ) :
                pending[ name ].append( ( _AddOption, option, row, defaults ) )

    # A group with no flag for this app is not created
    for name in order :
        if pending[ name ] :
            group = parser.add_argument_group( _GroupTitle( name ) )
            for Add, *arguments in pending[ name ] :
                Add( group, *arguments )

    args = parser.parse_args( argv ) # if argv is None : default = sys.argv[1:]

    # --statePlot is shorthand for --plotType state --showPlot
    if getattr( args, 'statePlot', False ) :
        args.plotType = 'state'
        args.showPlot = True

    # Required values when there is no config file to supply them
    if app == 'runNoConfig' :
        _Require( parser, args, ( 'targetNode', 'networkFile',
                                  'networkData' ) )

    if app == 'compare' and not args.configFile :
        _Require( parser, args, ( 'targetNode', 'networkData' ) )

        # CompareNetworks only runs genfixedhorizon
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
def _AddOption( group, option, row, defaults ):
    '''Add one CLI_OPTIONS row to group. The help text shows the app's own
       default ( ParseCmdLine defaults, by dest ) if it has one.'''

    names   = [ row[ 'short' ] ] if 'short' in row else []
    names  += [ option ]
    kwargs  = { k : v for k, v in row.items() if k not in ( 'short', 'apps' ) }
    dest    = row.get( 'dest', option.lstrip( '-' ) )
    default = defaults.get( dest, row.get( 'default' ) )
    kwargs[ 'help' ] = _HelpDefault( row[ 'help' ], default )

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

#--------------------------------------------------------------
def _ValidateOptions():
    '''Raise ValueError naming the row if a CLI_OPTIONS row has an unknown
       group or an unknown app. A misspelled app would otherwise drop the
       option from every app without a message. Runs at import.'''

    groups = { 'Configuration', 'Compare', 'WriteConfigs', 'Diagnostics' }
    groups |= set( PARAMETERS )

    for group, rows in CLI_OPTIONS.items() :
        if group not in groups :
            raise ValueError( f'CLI_OPTIONS unknown group {group}' )

        for option, row in rows.items() :
            unknown = set( row.get( 'apps', () ) ) - set( APPS )
            if unknown :
                raise ValueError( f'CLI_OPTIONS[ {group} ][ {option} ] '
                                  'unknown app ' +
                                  ' '.join( sorted( unknown ) ) )

_ValidateOptions()
