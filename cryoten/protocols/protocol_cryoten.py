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
import shutil
import subprocess


from cryoten.__init__ import Plugin
import pyworkflow.protocol.params as params
from pyworkflow.utils import Message
from pwem.protocols import EMProtocol
from pwem.objects import Volume

from cryoten.constants import CRYOTEN_DIC


class CryotenPrefixEnhace(EMProtocol):
    """
    This protocol will enhance the map using Cryoten software.
    """
    _label = 'enhance map'

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.outputFilePath = None  # Initialize the outputFilePath attribute

    # -------------------------- DEFINE param functions ----------------------
    def _defineParams(self, form):
        """ Define the input parameters that will be used.
        Params:
            form: this is the form to be populated with sections and params.
        """
        form.addHidden(params.GPU_LIST, params.StringParam, default='0', label="Choose GPU IDs",
                       help="Add a list of GPU devices that can be used")

        form.addSection(label=Message.LABEL_INPUT)

        form.addParam('inputVolume', params.PointerParam,
                      label='Input Volume',
                      pointerClass='Volume',
                      help='Select the volume to be processed.')

    # --------------------------- STEPS functions ------------------------------
    def _insertAllSteps(self):
        self._insertFunctionStep(self.runCryoTENStep)
        self._insertFunctionStep(self.createOutputStep)

    def get_conda_path(self):
        """Determine the path to the conda.sh script dynamically."""
        try:
            result = subprocess.run(['conda', 'info', '--base'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            base_path = result.stdout.decode('utf-8').strip()
            if result.returncode == 0 and base_path:
                return os.path.join(base_path, 'etc', 'profile.d', 'conda.sh')
            else:
                raise Exception(f"Failed to determine conda base path: {result.stderr.decode('utf-8')}")
        except Exception as e:
            raise Exception(f"An error occurred while determining conda path: {e}")

    def runCryoTENStep(self):
        inputMap = self.inputVolume.get().getFileName()
        mapName = os.path.splitext(os.path.basename(inputMap))[0]

        newName = f'{mapName}_cryoten.mrc'
        outputMap = self._getExtraPath(newName)
        self.outputFilePath = outputMap

        args = [os.path.abspath(inputMap), os.path.abspath(outputMap)]
        scriptPath = os.path.join(Plugin.getVar(CRYOTEN_DIC['home']), 'cryoten/eval.py')


        Plugin.runCondaCommand(
            self,
            args=" ".join(args),
            condaDic=CRYOTEN_DIC,
            program=f"python {scriptPath}",
            cwd=os.path.join(os.path.abspath(Plugin.getVar(CRYOTEN_DIC['home'])), 'cryoten')
        )

        resultsFolder = os.path.join(os.path.abspath(Plugin.getVar(CRYOTEN_DIC['home'])), 'cryoten/results')
        for item in os.listdir(resultsFolder):
            src = os.path.join(resultsFolder, item)
            dst = os.path.join(self._getExtraPath(), item)

            shutil.move(src, dst)

    def createOutputStep(self):
        if not self.outputFilePath:
            raise RuntimeError("Output file path is not set. Ensure runShellCommandsStep has been executed successfully.")

        outputVolume = Volume()
        outputVolume.setFileName(self.outputFilePath)

        # Copy the voxel size from the input volume to the output volume
        voxelSize = self.inputVolume.get().getSamplingRate()
        outputVolume.setSamplingRate(voxelSize)

        self._defineOutputs(outputVolume=outputVolume)
        self._defineSourceRelation(self.inputVolume, outputVolume)

    # --------------------------- INFO functions -----------------------------------
    def _validate(self):
        errors = []
        return errors

    def _summary(self):
        """ Summarize what the protocol has done"""
        summary = []
        summary.append(f"Output file path set to: {self.outputFilePath}")
        return summary

    def _methods(self):
        methods = []
        methods.append("This protocol enhances a map using the Cryoten software.")
        return methods

    def getGPUIds(self):
        return getattr(self, params.GPU_LIST).get().split(',')