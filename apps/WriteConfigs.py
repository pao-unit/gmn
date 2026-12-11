#! /usr/bin/env python3

# Python distribution modules
import configparser
from   os import mkdir, chdir

# Local modules
from gmn.CLI_Parser     import ParseCmdLine
from gmn.ConfigParser   import ApplyArgs
from gmn.ParameterTable import PARAMETERS
from gmn.Parameters     import Parameters

# This tool's values for the ABCD test network. They replace the
# ParameterTable defaults before the command line flags are applied, and
# are shown in -h. A flag overrides any of them, e.g. --predictionStart.
TEMPLATE = { 'predictionStart'  : 700,
             'predictionLength' : 300,
             'plotColumns'      : [ 'Out', 'A', 'B', 'C', 'D' ],
             'nodeInfo'         : 'Node description',
             'targetNode'       : 'Out',
             'networkFile'      :
             '../network/ABCD_Test/ABCD_Network_E3_T0_tau-1_CMI.pkl',
             'networkData'      : '../data/TestData_ABCD.csv' }

# The sweep : one file for each E and tau, and the base file name. Not
# Parameters values ; E and tau are set per file.
SWEEP = { 'E'           : [ 5, 6, 7, 8 ],
          'tau'         : [ -1, -2, -3 ],
          'baseFileStr' : 'ABCD_EX_tau-Y_TpZ' }

# Directory of the config files when --configDir is not given
CONFIG_DIR = './configTest'

#----------------------------------------------------------------------------
#----------------------------------------------------------------------------
def main():
    '''Write configuration files.
       Command line arguments include a list of E and list of tau.
       A .cfg file is created for each combination of E and tau.

       1) Create args.configDir directory
       2) In this dir create [args.E] directories (E*)
       3) In each E*/ create [args.tau] .cfg files as: *EX_tauY_TpZ.cfg
          where E(X), tau(Y), Tp(Z) are from the [args.E], [args.tau], args.Tp
          if outPath is not empty:
            'dataOutFile', 'plotFile' are set from the E(X), tau(Y), Tp(Z)

       Every parameter is written ( ParameterTable.py ) : its default, this
       tool's TEMPLATE value, or the command line flag. The flags are those
       of the other GMN apps ( -h ) ; --E and --tau are lists.
    '''

    args = ParseCmdLine( app = 'writeConfigs',
                          defaults = { **TEMPLATE, **SWEEP } )

    # The sweep : the flag, else this tool's default
    EList        = args.E           or SWEEP[ 'E' ]
    tauList      = args.tau         or SWEEP[ 'tau' ]
    baseFileStr  = args.baseFileStr or SWEEP[ 'baseFileStr' ]

    # ParameterTable defaults, then the template, then the command line
    # flags. args.E and args.tau are lists : parameters.E and parameters.tau
    # are set per file below.
    parameters = Parameters()
    for attribute, value in TEMPLATE.items() :
        setattr( parameters, attribute, value )

    ApplyArgs( args, parameters )

    # Based on args, create directories of E* each with tau*
    # First, create the configDir and change dir
    configDir = args.configDir or CONFIG_DIR

    try:
        mkdir( configDir )
    except FileExistsError:
        print( configDir, 'exists.' )

    chdir( configDir )

    # Create directories for E*
    for E in EList :
        try:
            mkdir( 'E' + str( E ) )
        except FileExistsError:
            pass

    for E in EList :
        parameters.E = E

        for tau in tauList :
            # Write config files for tau*
            parameters.tau = tau

            # File strings for .cfg, .csv, .png
            # Replace X Y Z : 'ABCD_EX_tau-Y_TpZ'
            baseStr = baseFileStr.replace( 'EX', 'E' + str(E),   1 )
            baseStr = baseStr.replace( 'tau-Y', 'tau' + str(tau),     1 )
            baseStr = baseStr.replace( 'TpZ', 'Tp' + str(parameters.Tp), 1 )

            configFile = baseStr + '.cfg'

            if len( parameters.outPath ) :
                parameters.dataOutFile = baseStr + '.csv'
                parameters.plotFile    = baseStr + '.png'
            else :
                parameters.dataOutFile = ''
                parameters.plotFile    = ''

            WriteConfig( parameters, './E' + str( E ), configFile )

#------------------------------------------------------------------------
#------------------------------------------------------------------------
def WriteConfig( parameters, configDir, configFile ):
    '''Write parameters as a config file : one key for each ParameterTable
       entry, in table order. A parameter that is None ( unset : chunks,
       kdWorkers, maxNodes ) is left out so the reader keeps its default.'''

    config = configparser.ConfigParser()
    config.optionxform = lambda option: option # preserve case

    for section, rows in PARAMETERS.items() :
        config[ section ] = {}

        for attribute, row in rows.items() :
            value = getattr( parameters, attribute )

            if value is None :
                continue

            # A list is written space separated, as ReadConfig reads it
            if isinstance( value, list ) :
                value = ' '.join( str( x ) for x in value )

            config[ section ][ row.get( 'key', attribute ) ] = str( value )

    with open( configDir + '/' + configFile, 'w' ) as cf:
        config.write( cf )

#----------------------------------------------------------------------------
# Provide for cmd line invocation and clean module loading
#----------------------------------------------------------------------------
if __name__ == "__main__":
    main()
