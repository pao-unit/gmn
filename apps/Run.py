#! /usr/bin/env python3

# Python distribution modules
from datetime import datetime

# Community modules

# Local modules
import gmn
from   gmn.CLI_Parser   import ParseCmdLine
from   gmn.ConfigParser import ReadConfig, ApplyArgs

#----------------------------------------------------------------------------
#----------------------------------------------------------------------------
def main():
    '''GMN application command line interface
       Runs a single GMN instance. See RunDir.py for parallel.'''

    startTime  = datetime.now()
    args       = ParseCmdLine()
    parameters = ReadConfig( args )

    # Command line flags over the config file : the mode below must
    # include a --mode flag ( gmn.GMN applies them again, harmlessly )
    ApplyArgs( args, parameters )

    # Exact mode match : anything else is an error
    mode = parameters.mode.lower()
    if mode not in ['generate', 'genfixedhorizon', 'forecast'] :
        raise ValueError( 'Run: mode must be generate, genfixedhorizon '
                          'or forecast, not ' + parameters.mode )

    # Instantiate and initialize GMN
    GMN = gmn.GMN( args, parameters )

    if mode == 'generate' :
        GMN.Generate() # Run GMN forward in time

    elif mode == 'genfixedhorizon' :
        _, scores = GMN.GenerateFixedHorizon()
        print( scores.to_string( index = False ) )
        GMN.PlotFixedHorizon()

    elif mode == 'forecast' :
        GMN.Forecast() # lib & pred forecast : no generation

    print( f'Elapsed time {datetime.now() - startTime}' )

#----------------------------------------------------------------------------
# Provide for cmd line invocation and clean module loading
#----------------------------------------------------------------------------
if __name__ == "__main__":
    main()
