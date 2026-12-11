# Python distribution modules
import configparser

# Local modules
from .Parameters     import Parameters
from .ParameterTable import PARAMETERS

# Typed accessors for ConfigMap rows. Bound to the class, not an
# instance : called as Getter( config, section, key ).
GetStr   = configparser.ConfigParser.get
GetInt   = configparser.ConfigParser.getint
GetFloat = configparser.ConfigParser.getfloat
GetBool  = configparser.ConfigParser.getboolean

# ParameterTable type -> accessor ( a list is read by _ListGetter )
Getters = { str : GetStr, int : GetInt, float : GetFloat, bool : GetBool }

#------------------------------------------------------------------------
def _ListGetter( items ):
    '''Accessor for a list parameter : the config value is space separated
       and each element is converted with items ( str, int or float ).
       An empty value is an empty list.'''

    def Getter( config, section, key ):
        return [ items( x ) for x in GetStr( config, section, key ).split() ]

    return Getter


# WHERE TO LOOK : the config file keys are not listed here. ConfigMap is
# derived from ParameterTable.PARAMETERS ( gmn/ParameterTable.py ), one row
# per parameter :
#   ( section, key, Parameters attribute, typed accessor )
# ReadConfig() overlays only the keys present in the file, so this is also
# the authority on which sections & keys are recognised. To add a config
# key, add a parameter entry in ParameterTable.py ; nothing changes here.
ConfigMap = tuple( ( section, row.get( 'key', attribute ), attribute,
                     _ListGetter( row.get( 'items', int ) )
                     if row[ 'type' ] is list else Getters[ row[ 'type' ] ] )
                   for section, rows in PARAMETERS.items()
                   for attribute, row in rows.items() )

# CLI args attributes that override Parameters when given ( not None ) :
# every parameter that has a command line flag ( ParameterTable cli not
# False ). The argparse defaults for these are None precisely so that an
# absent flag cannot clobber a config file value.
ArgsOverrides = tuple( attribute
                       for rows in PARAMETERS.values()
                       for attribute, row in rows.items()
                       if row.get( 'cli', True ) )

#------------------------------------------------------------------------
#------------------------------------------------------------------------
def ApplyArgs( args, parameters ):
    '''Overlay explicitly given args onto parameters.

    The one merge point for Run.py, RunNoConfig.py, CompareNetworks.py
    and interpreter use : precedence is Parameters default < config file
    < args ( a command line flag wins over the config file ). Only the
    attributes named in ArgsOverrides are considered, and only when
    not None.
    '''

    for name in ArgsOverrides :
        value = getattr( args, name, None )

        if value is not None :
            setattr( parameters, name, value )

#------------------------------------------------------------------------
#------------------------------------------------------------------------
def ReadConfig( args, configurationFile = None ):
    '''Read configuration file, parse into Parameters object.

    A partial config file is valid : only the keys present are read,
    every other Parameters attribute keeps the default assigned in
    Parameters.__init__. Absent sections are ignored, so a config file
    may specify [EDM] alone. Unrecognised sections & keys are reported
    so that a misspelled key is not silently defaulted.
    '''

    configFile = None

    if not configurationFile:
        configFile = args.configFile

    else :
        configFile = configurationFile

    if not configFile:
        raise RuntimeError( "ReadConfig(): configFile not specified." )

    config = configparser.ConfigParser()

    if not config.read( configFile ):
        raise RuntimeError( 'ReadConfig(): failed to read ' + configFile )

    # Overlay config file values onto the Parameters defaults
    param = Parameters()

    for section, key, attribute, Getter in ConfigMap :

        if config.has_option( section, key ) :
            setattr( param, attribute, Getter( config, section, key ) )

    ReportUnknown( configFile, config )

    return param

#------------------------------------------------------------------------
#------------------------------------------------------------------------
def ReportUnknown( configFile, config ):
    '''Print config file sections & keys that are not in ConfigMap.

    Since omitted keys now fall back to defaults, a misspelled key would
    otherwise be silently ignored instead of raising as it once did.
    '''

    knownSections = { row[0] for row in ConfigMap }

    # configparser lowercases option names : match ConfigMap the same way
    knownKeys = { ( row[0], config.optionxform( row[1] ) )
                  for row in ConfigMap }

    for section in config.sections() :

        if section not in knownSections :
            print( 'ReadConfig():', configFile, ': unknown section [' +
                   section + ']', flush = True )
            continue

        for key in config.options( section ) :

            if ( section, key ) not in knownKeys :
                print( 'ReadConfig():', configFile, ': unknown key', key,
                       'in [' + section + ']', flush = True )
