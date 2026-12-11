'''High level tests of the parameter table, the config file reader and the
per-app command line parsers. No network is run.'''

# Python distribution modules
import pytest

# Local modules
from gmn.CLI_Parser     import ParseCmdLine
from gmn.ConfigParser   import ReadConfig, ApplyArgs, ConfigMap
from gmn.Parameters     import Parameters
from gmn.ParameterTable import PARAMETERS, _Validate

#----------------------------------------------------------------------
def test_table_drives_parameters_and_config( tmp_path ):
    '''Parameters() and ConfigMap are generated from PARAMETERS, config
       values are read with their types, and a malformed entry is
       rejected.'''

    entries = [ ( section, attribute, row )
                for section, rows in PARAMETERS.items()
                for attribute, row in rows.items() ]

    # Every entry is a Parameters attribute with its default
    parameters = Parameters()
    for section, attribute, row in entries :
        assert getattr( parameters, attribute ) == row[ 'default' ]

    # Every entry is a config key, and no other key exists
    assert { ( s, k, a ) for s, k, a, _ in ConfigMap } == \
           { ( s, r.get( 'key', a ), a ) for s, a, r in entries }

    # A config file reads as str, int, float, bool and lists
    cfg = tmp_path / 'types.cfg'
    cfg.write_text( '[GMN]\nkernel = False\n[Network]\ntargetNode = Out\n'
                    '[EDM]\nE = 5\ntheta = 1.5\nvalidLib = 1 2 3\n'
                    '[I/O]\nplotColumns = Out A\nfigureSize = 5 4.5\n' )
    read = ReadConfig( ParseCmdLine( [ '-i', str( cfg ) ] ) )

    assert read.targetNode == 'Out' and read.E == 5 and read.theta == 1.5
    assert read.kernel is False
    assert read.validLib == [ 1, 2, 3 ]
    assert read.plotColumns == [ 'Out', 'A' ]
    assert read.figureSize == [ 5.0, 4.5 ]

    # The table check names a malformed entry
    good = dict( default = 1, type = int, help = 'h' )
    for bad in ( dict( good, defualt = 2 ),             # unknown field
                 dict( default = 'x', type = int, help = 'h' ),
                 dict( good, apps = ( 'noSuchApp', ) ),
                 dict( default = 1, type = int ) ) :    # no help
        with pytest.raises( ValueError ) :
            _Validate( { 'S' : { 'attribute' : bad } } )

#----------------------------------------------------------------------
def test_precedence_default_config_flag( tmp_path ):
    '''Parameters default, then the config file, then a command line flag.
       A flag not given is None and changes nothing.'''

    cfg = tmp_path / 'p.cfg'
    cfg.write_text( '[GMN]\nkernel = False\n[EDM]\nE = 5\n' )

    def Merged( argv, config = True ):
        args = ParseCmdLine( ( [ '-i', str( cfg ) ] if config else
                               [ '-i', 'x' ] ) + argv )
        P    = ReadConfig( args ) if config else Parameters()
        ApplyArgs( args, P )
        return args, P

    args, P = Merged( [], config = False )      # default only
    assert args.E is None and P.E == 3 and P.kernel is True

    assert Merged( [] )[ 1 ].E == 5             # config over default
    assert Merged( [ '--E', '7' ] )[ 1 ].E == 7 # flag over config

    # bool : --x and --noX, one destination
    assert Merged( [] )[ 1 ].kernel is False
    assert Merged( [ '--kernel' ] )[ 1 ].kernel is True
    assert Merged( [ '--noKernel' ], config = False )[ 1 ].kernel is False

#----------------------------------------------------------------------
def test_each_app_parses_only_its_flags( capsys ):
    '''An app accepts its own flags, rejects the others, and lists only
       its own in -h.'''

    def Rejected( argv, app ):
        with pytest.raises( SystemExit ) :
            ParseCmdLine( argv, app = app )

    # compare : needs -i or --targetNode and --networkData ; mode is fixed
    compare = [ '--networks', 'a.pkl', '-tn', 'Out', '-nd', 'd.csv' ]
    args    = ParseCmdLine( compare, app = 'compare' )
    assert args.networks == [ 'a.pkl' ] and args.mode == 'genfixedhorizon'
    Rejected( [ '--networks', 'a.pkl' ], 'compare' )      # no -tn -nd
    Rejected( compare + [ '--backend', 'serial' ], 'compare' )
    Rejected( compare + [ '--configDir', 'x' ], 'compare' )

    # runNoConfig : the target, network file and data are required
    Rejected( [], 'runNoConfig' )
    ParseCmdLine( [ '-tn', 'Out', '-nf', 'n.pkl', '-nd', 'd.csv' ],
                  app = 'runNoConfig' )

    # run has no --networks or --threads ; runDir has --threads and -d
    Rejected( [ '-i', 'x', '--networks', 'a.pkl' ], 'run' )
    Rejected( [ '-i', 'x', '--threads', '2' ], 'run' )
    assert ParseCmdLine( [ '-d', 'x', '--threads', '2' ],
                         app = 'runDir' ).threads == 2

    # writeConfigs takes lists of E and tau
    args = ParseCmdLine( [ '--E', '3', '4', '--tau', '-1', '-2' ],
                         app = 'writeConfigs' )
    assert args.E == [ 3, 4 ] and args.tau == [ -1, -2 ]

    # -h of compare : its I/O options, and not a parameter it does not use
    with pytest.raises( SystemExit ) :
        ParseCmdLine( [ '-h' ], app = 'compare' )

    help = capsys.readouterr().out
    assert '--backend' not in help
    assert help.index( 'I/O' ) < help.index( '--reportFile' ) < \
           help.index( 'Multiprocessing' )
