# **************************************************************************
# *
# * Authors: Javier Sanchez
# *          Blanca Pueche (blanca.pueche@cnb.csic.es)
# *
# * Unidad de  Bioinformatica of Centro Nacional de Biotecnologia , CSIC
# *
# * This program is free software; you can redistribute it and/or modify
# * it under the terms of the GNU General Public License as published by
# * the Free Software Foundation; either version 3 of the License, or
# * (at your option) any later version.
# *
# * This program is distributed in the hope that it will be useful,
# * but WITHOUT ANY WARRANTY; without even the implied warranty of
# * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# * GNU General Public License for more details.
# *
# * You should have received a copy of the GNU General Public License
# * along with this program; if not, write to the Free Software
# * Foundation, Inc., 59 Temple Place, Suite 330, Boston, MA
# * 02111-1307  USA
# *
# *  All comments concerning this program package may be sent to the
# *  e-mail address 'scipion@cnb.csic.es'
# *
# **************************************************************************
import os
import pwem
from pyworkflow import VarTypes, MODELLING
from pyworkflow.utils import Environ
from scipion.install.funcs import InstallHelper
from cryoten.constants import CRYOTEN_DIC

__version__ = CRYOTEN_DIC['version']
_references = ['cryoten2025']

CRYOTEN_HOME = CRYOTEN_DIC['home']
CRYOTEN_ENV_ACTIVATION = 'CRYOTEN_ENV_ACTIVATION'

DEFAULT_VERSION = CRYOTEN_DIC['version']
VERSIONS = [DEFAULT_VERSION]
DEFAULT_ACTIVATION_CMD = "conda activate cryoten_env"


class Plugin(pwem.Plugin):
    _homeVar = CRYOTEN_HOME
    _pathVars = [CRYOTEN_HOME]
    _supportedVersions = [DEFAULT_VERSION]
    _url = "https://github.com/jianlin-cheng/cryoten"
    _processingField = [MODELLING]

    @classmethod
    def _defineVariables(cls):
        cls._defineEmVar(
            CRYOTEN_HOME,
            f"cryoten-{DEFAULT_VERSION}",
            description='Path to the CryoTEN installation folder',
            var_type=VarTypes.PATH
        )

        cls._defineVar(
            CRYOTEN_ENV_ACTIVATION,
            DEFAULT_ACTIVATION_CMD,
            description='CryoTEN environment activation command',
            var_type=VarTypes.STRING
        )

    @classmethod
    def getEnviron(cls):
        """ Setup environment variables needed to launch CryoTEN. """
        environ = Environ(os.environ)

        environ.update({
            'PATH': Plugin.getHome()
        }, position=Environ.BEGIN)

        return environ

    @classmethod
    def getCryotenEnvActivation(cls):
        return cls.getVar(CRYOTEN_ENV_ACTIVATION)

    @classmethod
    def getDependencies(cls):
        condaActivationCmd = cls.getCondaActivationCmd()
        neededProgs = ['git', 'wget']

        if not condaActivationCmd:
            neededProgs.append('conda')

        return neededProgs

    @classmethod
    def defineBinaries(cls, env):
        for ver in VERSIONS:
            cls.addCryotenPackage(env, ver,
                                  default=ver == DEFAULT_VERSION)

    @classmethod
    def addCryotenPackage(cls, env, version, default=False):

        installer = InstallHelper(
            'cryoten',
            packageHome=cls.getVar(CRYOTEN_HOME),
            packageVersion=version
        )

        installer.addCommand(
            "git clone https://github.com/jianlin-cheng/cryoten",
            "cryoten_cloned"
        ).addCommand(
            "cd cryoten && "
            "if [ ! -f cryoten_v2.ckpt ]; then "
            "wget https://zenodo.org/records/14736781/files/cryoten_v2.ckpt; fi && "
            "mv cryoten_v2.ckpt cryoten.ckpt",
            "cryoten_weights"
        ).addCommand(
            f"cd cryoten && conda env create -f environment.yaml -n cryoten-{version}",
            "cryoten_env_created"
        ).addCommand(
            "touch cryoten_installed",
            "cryoten_installed"
        )

        installer.addPackage(
            env,
            dependencies=['conda', 'pip', 'git', 'wget'],
            default=default
        )

    @classmethod
    def getEnvName(cls, packageDictionary):
        """ This function returns the name of the conda enviroment for a given package. """
        return '{}-{}'.format(packageDictionary['name'], packageDictionary['version'])

    @classmethod
    def getEnvActivationCommand(cls, packageDictionary, condaHook=True):
        """ This function returns the conda enviroment activation command for a given package. """
        return '{}conda activate {}'.format(cls.getCondaActivationCmd() if condaHook else '',
                                            cls.getEnvName(packageDictionary))


    @classmethod
    def runCondaCommand(cls, protocol, args, condaDic, program, cwd=None, popen=False, silent=True, retOut=False):
        """ General function to run conda commands """
        result = None
        fullProgram = f'{cls.getEnvActivationCommand(condaDic)} && {program} '
        if not popen and not retOut:
            protocol.runJob(fullProgram, args, env=cls.getEnviron(), cwd=cwd, numberOfThreads=1)
        else:
            if not retOut:
                kwargs = {}
                if silent:
                    kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
                run(fullProgram + args, env=cls.getEnviron(), cwd=cwd, shell=True, **kwargs)
            else:
                result = subprocess.check_output(fullProgram + args, cwd=cwd, shell=True, text=True)
        return result
