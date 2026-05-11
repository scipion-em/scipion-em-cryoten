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
    Enhances cryo-EM density maps using CryoTEN in order to improve the
    visibility of structural features and facilitate downstream biological
    interpretation of reconstructed volumes.

    AI Generated:

    Enhance Map (CryotenPrefixEnhace) — User Manual
        Overview

        The Enhance Map protocol applies CryoTEN-based enhancement to a cryo-EM density map in order
        to improve the interpretability of structural information. In many cryo-EM reconstructions,
        the overall molecular architecture may be visible while finer details such as secondary
        structure boundaries, local connectivity, or weak peripheral features remain difficult to
        inspect. This protocol is intended to increase the local readability of the map while
        preserving its biological content.

        For biological users, this protocol is particularly useful during the transition from map
        reconstruction to structural interpretation. Enhanced maps can facilitate visual inspection,
        model building, identification of domain boundaries, and qualitative comparison between
        related conformational states. The objective is not to create artificial structural
        information, but to improve the accessibility of information that is already present in the
        experimental reconstruction.

        Inputs and Biological Context

        The protocol requires a single cryo-EM volume as input. In most practical situations, this
        volume corresponds to a refined reconstruction that already contains the main structural
        features of the macromolecule. The enhancement is most meaningful when the input map is
        sufficiently well reconstructed but still limited by uneven local contrast or moderate
        blurring.

        From a biological perspective, enhancement is especially valuable when examining flexible
        assemblies, large complexes with locally variable resolution, or particles containing weakly
        resolved peripheral regions. In such systems, biologically important details may be present
        but difficult to interpret without additional local contrast improvement.

        Purpose of Map Enhancement

        Cryo-EM maps frequently contain a mixture of strongly resolved and weakly resolved regions.
        Core structural domains may appear clear, while loops, interfaces, and flexible appendages
        remain difficult to distinguish. Enhancement aims to improve the visibility of such features
        so that the biological organization of the particle becomes easier to assess.

        This is particularly relevant for identifying secondary-structure elements, clarifying local
        boundaries between domains, and examining subtle structural differences between related maps.
        For users performing atomic interpretation, enhancement often provides a more intuitive view
        of the density before formal modeling begins.

        Outputs and Interpretation

        The protocol produces an enhanced volume that preserves the sampling characteristics of the
        original reconstruction. This allows the output to remain directly compatible with downstream
        cryo-EM analysis workflows, including visualization, fitting, classification, and structural
        interpretation.

        Biologically, the enhanced map should be interpreted as an aid for observation rather than as
        independent structural evidence. Regions that become more visible after enhancement should
        still be evaluated in the context of the original density quality, local resolution, and
        experimental confidence. Enhancement can improve visibility, but it does not replace the need
        for critical structural validation.

        Practical Recommendations

        In routine practice, this protocol is especially useful when a reconstruction already captures
        the overall fold of a macromolecule but local details remain difficult to inspect. It can be
        beneficial before manual segmentation, preliminary model tracing, or exploratory comparison of
        alternative conformational states.

        Users should nevertheless remain cautious when interpreting very weak density. Enhancement may
        make subtle regions easier to visualize, but biologically meaningful conclusions should always
        remain consistent with the underlying experimental data.

        Final Perspective

        For many cryo-EM studies, enhancement represents an important interpretative step between map
        reconstruction and biological analysis. By improving local contrast and structural readability,
        this protocol helps transform a raw reconstructed density into a more informative map that can
        be more effectively examined, understood, and used for downstream structural reasoning.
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
