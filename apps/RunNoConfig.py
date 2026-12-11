#! /usr/bin/env python3

# Python distribution

# Community
import gmn

# Local
from gmn.CLI_Parser   import ParseCmdLine
from gmn.ConfigParser import ApplyArgs
from gmn.Parameters import Parameters

#----------------------------------------------------------------------------
#----------------------------------------------------------------------------
def main():
    '''Run GMN without a config file. Parameters set by command line args.
       Defaults are in ParameterTable.py, flags in -h.
    '''

    args = ParseCmdLine( app = 'runNoConfig' )

    if args.verbose :
        print( args )

    # Parameters defaults, then the command line flags ( gmn.GMN applies
    # them again, harmlessly ) : the mode below must include a --mode flag
    P = Parameters()
    ApplyArgs( args, P )

    # Exact mode match : anything else is an error
    mode = P.mode.lower()
    if mode not in ['generate', 'genfixedhorizon', 'forecast'] :
        raise ValueError( 'RunNoConfig: mode must be generate, '
                          'genfixedhorizon or forecast, not ' + P.mode )

    # Instantiate and initialize GMN
    G = gmn.GMN( args, P )

    if mode == 'generate' :
        G.Generate() # Run GMN forward in time

    elif mode == 'genfixedhorizon' :
        _, scores = G.GenerateFixedHorizon()
        print( scores.to_string( index = False ) )
        G.PlotFixedHorizon()

    elif mode == 'forecast' :
        G.Forecast() # lib & pred forecast : no generation

#----------------------------------------------------------------------------
# Provide for cmd line invocation and clean module loading
if __name__ == "__main__":
    main()
