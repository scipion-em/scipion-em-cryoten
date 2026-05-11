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


from cryoten.__init__ import Plugin
import pyworkflow.protocol.params as params
from pyworkflow.utils import Message
from pwem.protocols import EMProtocol
from pwem.objects import Volume

from cryoten.constants import CRYOTEN_DIC


class CryotenPrefixEnhace(EMProtocol):
    """
    Enhances a cryo-EM density map using CryoTEN.

    AI Generated:

    CryoTEN Enhance Map (CryotenPrefixEnhace) — User Manual
        Overview

        The CryoTEN Enhance Map protocol improves the interpretability of a cryo-EM density map
        using the CryoTEN deep-learning enhancement framework. Its main goal is to generate
        an enhanced version of an input volume in which structural features become sharper
        and easier to inspect.

        For biological users, this protocol is typically applied after map reconstruction,
        once a density map has already been generated and the next step involves
        interpretation, visualization, model building, or comparison with atomic structures.

        Inputs and General Workflow

        The protocol requires a single input:

        - An input 3D cryo-EM volume.

        During execution, the protocol takes the selected input map and sends it to the
        CryoTEN evaluation pipeline. CryoTEN processes the volume and generates an enhanced
        output map.

        The output map is stored inside the protocol working directory and is registered
        as a new Scipion volume object.

        Processing Workflow

        The protocol performs the following operations:

        - Reads the input map filename.
        - Creates a new output filename by appending the suffix `_cryoten`.
        - Launches the CryoTEN evaluation script inside the CryoTEN conda environment.
        - Moves all generated result files from the CryoTEN results directory into the
          protocol output directory.
        - Registers the enhanced map as protocol output.

        The protocol therefore acts as a lightweight wrapper around the CryoTEN
        inference pipeline while keeping the output integrated into the Scipion project.

        Output Volume

        The main output is:

        - An enhanced 3D volume.

        The protocol preserves the voxel size (sampling rate) of the original input map.
        This is biologically important because the enhanced map remains directly compatible
        with downstream interpretation, rigid fitting, flexible fitting, and model validation.

        Biological Interpretation

        CryoTEN enhancement is especially useful when the original cryo-EM map contains
        noisy or weakly resolved regions that make structural interpretation difficult.

        In practical workflows, enhanced maps are often used for:

        - Visual inspection of structural features
        - Improving side-chain or backbone interpretability
        - Facilitating manual or automatic atomic model building
        - Comparing structural regions before and after enhancement

        However, users should interpret enhancement cautiously. CryoTEN modifies the map
        appearance computationally, so the enhanced density should not automatically be
        considered a direct physical representation of the experimental signal.

        Practical Recommendations

        For routine cryo-EM work, this protocol is most useful when:

        - the reconstructed map is already reasonably correct,
        - local interpretability is limited by noise or low contrast,
        - downstream model building would benefit from sharper density.

        It is generally advisable to compare the enhanced map with the original map
        during interpretation rather than relying exclusively on the enhanced output.

        Execution Notes

        Internally, the protocol stores the generated enhanced map path during execution.
        If the CryoTEN run fails and no output path is produced, the protocol will stop
        before creating outputs.

        In addition to the final enhanced map, auxiliary files generated by CryoTEN
        are also copied into the protocol extra directory for inspection or debugging.

        Final Perspective

        CryoTEN enhancement provides a convenient deep-learning-based post-processing step
        for cryo-EM maps.

        For most structural biology users, its main value lies in improving visual clarity
        and assisting downstream structural interpretation while preserving the original
        voxel calibration of the experimental map.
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
        form.addSection(label=Message.LABEL_INPUT)

        form.addParam('inputVolume', params.PointerParam,
                      label='Input Volume',
                      pointerClass='Volume',
                      help='Select the volume to be processed.')

    # --------------------------- STEPS functions ------------------------------
    def _insertAllSteps(self):
        self._insertFunctionStep(self.runCryoTENStep)
        self._insertFunctionStep(self.createOutputStep)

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
        summary = []
        return summary

    def _methods(self):
        methods = []
        return methods
