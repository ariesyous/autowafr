/**
 * Well-Architected Review Report Generator
 * 
 * Generates professional .docx reports from WAR analysis results
 * 
 * Usage: node report_generator.js <analysis_json_path> [output_path]
 */

const {
    Document,
    Packer,
    Paragraph,
    TextRun,
    Table,
    TableRow,
    TableCell,
    HeadingLevel,
    AlignmentType,
    BorderStyle,
    WidthType,
    ShadingType,
    PageBreak,
    LevelFormat,
    TableOfContents,
    Header,
    Footer,
    PageNumber
} = require('docx');
const fs = require('fs');
const path = require('path');

// Color scheme for risk levels
const COLORS = {
    HIGH_RISK: "F44336",      // Red
    MEDIUM_RISK: "FF9800",    // Orange
    LOW_RISK: "4CAF50",       // Green
    NOT_APPLICABLE: "9E9E9E", // Gray
    HEADER_BG: "1976D2",      // Blue
    HEADER_TEXT: "FFFFFF",    // White
    TABLE_HEADER: "E3F2FD",   // Light blue
    BORDER: "CCCCCC"
};

// Standard border
const border = { style: BorderStyle.SINGLE, size: 1, color: COLORS.BORDER };
const borders = { top: border, bottom: border, left: border, right: border };

/**
 * Generate the full WAR report
 */
async function generateReport(analysisData, outputPath) {
    const doc = new Document({
        styles: {
            default: {
                document: {
                    run: { font: "Arial", size: 24 } // 12pt
                }
            },
            paragraphStyles: [
                {
                    id: "Heading1",
                    name: "Heading 1",
                    basedOn: "Normal",
                    next: "Normal",
                    quickFormat: true,
                    run: { size: 36, bold: true, font: "Arial", color: "1976D2" },
                    paragraph: { spacing: { before: 400, after: 200 }, outlineLevel: 0 }
                },
                {
                    id: "Heading2",
                    name: "Heading 2",
                    basedOn: "Normal",
                    next: "Normal",
                    quickFormat: true,
                    run: { size: 28, bold: true, font: "Arial", color: "333333" },
                    paragraph: { spacing: { before: 300, after: 150 }, outlineLevel: 1 }
                },
                {
                    id: "Heading3",
                    name: "Heading 3",
                    basedOn: "Normal",
                    next: "Normal",
                    quickFormat: true,
                    run: { size: 24, bold: true, font: "Arial" },
                    paragraph: { spacing: { before: 200, after: 100 }, outlineLevel: 2 }
                }
            ]
        },
        numbering: {
            config: [
                {
                    reference: "bullets",
                    levels: [{
                        level: 0,
                        format: LevelFormat.BULLET,
                        text: "•",
                        alignment: AlignmentType.LEFT,
                        style: { paragraph: { indent: { left: 720, hanging: 360 } } }
                    }]
                },
                {
                    reference: "numbers",
                    levels: [{
                        level: 0,
                        format: LevelFormat.DECIMAL,
                        text: "%1.",
                        alignment: AlignmentType.LEFT,
                        style: { paragraph: { indent: { left: 720, hanging: 360 } } }
                    }]
                }
            ]
        },
        sections: [{
            properties: {
                page: {
                    size: { width: 12240, height: 15840 },
                    margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 }
                }
            },
            headers: {
                default: new Header({
                    children: [
                        new Paragraph({
                            children: [
                                new TextRun({
                                    text: `Well-Architected Review: ${analysisData.workload_name}`,
                                    size: 20,
                                    color: "666666"
                                })
                            ],
                            alignment: AlignmentType.RIGHT
                        })
                    ]
                })
            },
            footers: {
                default: new Footer({
                    children: [
                        new Paragraph({
                            children: [
                                new TextRun({ text: "Page ", size: 20 }),
                                new TextRun({ children: [PageNumber.CURRENT], size: 20 }),
                                new TextRun({ text: " of ", size: 20 }),
                                new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 20 })
                            ],
                            alignment: AlignmentType.CENTER
                        })
                    ]
                })
            },
            children: [
                // Title page
                ...createTitlePage(analysisData),
                
                // Table of Contents
                new Paragraph({ children: [new PageBreak()] }),
                new Paragraph({
                    heading: HeadingLevel.HEADING_1,
                    children: [new TextRun("Table of Contents")]
                }),
                new TableOfContents("Table of Contents", {
                    hyperlink: true,
                    headingStyleRange: "1-3"
                }),
                
                // Executive Summary
                new Paragraph({ children: [new PageBreak()] }),
                ...createExecutiveSummary(analysisData),
                
                // Risk Summary
                new Paragraph({ children: [new PageBreak()] }),
                ...createRiskSummary(analysisData),
                
                // Pillar Details
                ...createPillarSections(analysisData),
                
                // Appendix
                new Paragraph({ children: [new PageBreak()] }),
                ...createAppendix(analysisData)
            ]
        }]
    });

    const buffer = await Packer.toBuffer(doc);
    fs.writeFileSync(outputPath, buffer);
    console.log(`Report generated: ${outputPath}`);
    return outputPath;
}

/**
 * Create title page
 */
function createTitlePage(data) {
    return [
        new Paragraph({ spacing: { before: 2000 } }),
        new Paragraph({
            children: [
                new TextRun({
                    text: "AWS Well-Architected Review",
                    size: 56,
                    bold: true,
                    color: "1976D2"
                })
            ],
            alignment: AlignmentType.CENTER
        }),
        new Paragraph({ spacing: { before: 400 } }),
        new Paragraph({
            children: [
                new TextRun({
                    text: data.workload_name,
                    size: 44,
                    bold: true
                })
            ],
            alignment: AlignmentType.CENTER
        }),
        new Paragraph({ spacing: { before: 1000 } }),
        new Paragraph({
            children: [
                new TextRun({
                    text: `Review Date: ${new Date().toLocaleDateString()}`,
                    size: 24
                })
            ],
            alignment: AlignmentType.CENTER
        }),
        new Paragraph({
            children: [
                new TextRun({
                    text: `Generated by WAR Automation Tool`,
                    size: 20,
                    color: "666666"
                })
            ],
            alignment: AlignmentType.CENTER,
            spacing: { before: 200 }
        })
    ];
}

/**
 * Create executive summary section
 */
function createExecutiveSummary(data) {
    const elements = [
        new Paragraph({
            heading: HeadingLevel.HEADING_1,
            children: [new TextRun("Executive Summary")]
        }),
        new Paragraph({
            children: [
                new TextRun({
                    text: `This Well-Architected Review was conducted for ${data.workload_name}. ` +
                          `The review analyzed ${data.total_questions} questions across ${data.pillar_analyses.length} pillars ` +
                          `of the AWS Well-Architected Framework.`
                })
            ],
            spacing: { after: 200 }
        })
    ];

    // Key findings
    elements.push(
        new Paragraph({
            heading: HeadingLevel.HEADING_2,
            children: [new TextRun("Key Findings")]
        })
    );

    const highRiskCount = data.high_risk_items?.length || 0;
    const mediumRiskCount = data.medium_risk_items?.length || 0;

    elements.push(
        new Paragraph({
            numbering: { reference: "bullets", level: 0 },
            children: [
                new TextRun({ text: `${highRiskCount} High Risk`, bold: true, color: COLORS.HIGH_RISK }),
                new TextRun(" items requiring immediate attention")
            ]
        }),
        new Paragraph({
            numbering: { reference: "bullets", level: 0 },
            children: [
                new TextRun({ text: `${mediumRiskCount} Medium Risk`, bold: true, color: COLORS.MEDIUM_RISK }),
                new TextRun(" items requiring planned remediation")
            ]
        }),
        new Paragraph({
            numbering: { reference: "bullets", level: 0 },
            children: [
                new TextRun(`${data.questions_answered} of ${data.total_questions} questions answered with sufficient information`)
            ]
        })
    );

    // Coverage note
    if (data.coverage_report) {
        elements.push(
            new Paragraph({
                children: [
                    new TextRun({
                        text: `Coverage Score: ${(data.coverage_report.overall_coverage_score * 100).toFixed(0)}%`,
                        bold: true
                    })
                ],
                spacing: { before: 200 }
            })
        );
    }

    return elements;
}

/**
 * Create risk summary table
 */
function createRiskSummary(data) {
    const elements = [
        new Paragraph({
            heading: HeadingLevel.HEADING_1,
            children: [new TextRun("Risk Summary")]
        })
    ];

    // Summary table by pillar
    const tableRows = [
        // Header row
        new TableRow({
            children: [
                createHeaderCell("Pillar", 3000),
                createHeaderCell("High Risk", 1500),
                createHeaderCell("Medium Risk", 1500),
                createHeaderCell("Questions", 1500),
                createHeaderCell("Coverage", 1500)
            ]
        })
    ];

    // Data rows
    for (const pillar of data.pillar_analyses) {
        tableRows.push(
            new TableRow({
                children: [
                    createDataCell(pillar.pillar_name, 3000),
                    createDataCell(pillar.high_risk_count.toString(), 1500, pillar.high_risk_count > 0 ? COLORS.HIGH_RISK : null),
                    createDataCell(pillar.medium_risk_count.toString(), 1500, pillar.medium_risk_count > 0 ? COLORS.MEDIUM_RISK : null),
                    createDataCell(`${pillar.questions_answered}/${pillar.questions_total}`, 1500),
                    createDataCell(`${(pillar.coverage_score * 100).toFixed(0)}%`, 1500)
                ]
            })
        );
    }

    elements.push(
        new Table({
            width: { size: 100, type: WidthType.PERCENTAGE },
            columnWidths: [3000, 1500, 1500, 1500, 1500],
            rows: tableRows
        })
    );

    // High risk items detail
    if (data.high_risk_items && data.high_risk_items.length > 0) {
        elements.push(
            new Paragraph({ spacing: { before: 400 } }),
            new Paragraph({
                heading: HeadingLevel.HEADING_2,
                children: [new TextRun("High Risk Items")]
            })
        );

        for (const item of data.high_risk_items) {
            elements.push(
                new Paragraph({
                    numbering: { reference: "bullets", level: 0 },
                    children: [
                        new TextRun({ text: `[${item.question_id}] `, bold: true }),
                        new TextRun(item.question_text)
                    ]
                }),
                new Paragraph({
                    children: [
                        new TextRun({ text: "   → ", color: COLORS.HIGH_RISK }),
                        new TextRun({ text: item.justification, italics: true, size: 22 })
                    ]
                })
            );
        }
    }

    return elements;
}

/**
 * Create detailed pillar sections
 */
function createPillarSections(data) {
    const elements = [];

    for (const pillar of data.pillar_analyses) {
        // Page break before each pillar
        elements.push(new Paragraph({ children: [new PageBreak()] }));

        elements.push(
            new Paragraph({
                heading: HeadingLevel.HEADING_1,
                children: [new TextRun(`${pillar.pillar_code}: ${pillar.pillar_name}`)]
            }),
            new Paragraph({
                children: [
                    new TextRun({
                        text: `Coverage: ${(pillar.coverage_score * 100).toFixed(0)}% | `,
                        bold: true
                    }),
                    new TextRun({ text: `High Risk: ${pillar.high_risk_count} | `, color: COLORS.HIGH_RISK }),
                    new TextRun({ text: `Medium Risk: ${pillar.medium_risk_count}`, color: COLORS.MEDIUM_RISK })
                ],
                spacing: { after: 300 }
            })
        );

        // Questions
        for (const answer of pillar.answers) {
            elements.push(
                new Paragraph({
                    heading: HeadingLevel.HEADING_3,
                    children: [new TextRun(`${answer.question_id}: ${answer.question_text}`)]
                })
            );

            // Answer status with color coding
            const riskColor = getRiskColor(answer.risk_level);
            elements.push(
                new Paragraph({
                    children: [
                        new TextRun({ text: "Answer: ", bold: true }),
                        new TextRun({ text: answer.answer.toUpperCase(), bold: true }),
                        new TextRun(" | "),
                        new TextRun({ text: "Risk: ", bold: true }),
                        new TextRun({ text: answer.risk_level.toUpperCase(), bold: true, color: riskColor }),
                        new TextRun(" | "),
                        new TextRun({ text: `Confidence: ${(answer.confidence * 100).toFixed(0)}%` })
                    ]
                })
            );

            // Justification
            elements.push(
                new Paragraph({
                    children: [
                        new TextRun({ text: "Justification: ", bold: true }),
                        new TextRun(answer.justification)
                    ],
                    spacing: { before: 100 }
                })
            );

            // Notes for WAT
            if (answer.notes) {
                elements.push(
                    new Paragraph({
                        children: [
                            new TextRun({ text: "WAT Notes: ", bold: true }),
                            new TextRun({ text: answer.notes, italics: true })
                        ]
                    })
                );
            }

            // Best practices met/gaps
            if (answer.best_practices_met && answer.best_practices_met.length > 0) {
                elements.push(
                    new Paragraph({
                        children: [new TextRun({ text: "Best Practices Met:", bold: true, color: COLORS.LOW_RISK })],
                        spacing: { before: 100 }
                    })
                );
                for (const bp of answer.best_practices_met) {
                    elements.push(
                        new Paragraph({
                            numbering: { reference: "bullets", level: 0 },
                            children: [new TextRun({ text: `✓ ${bp}`, color: COLORS.LOW_RISK })]
                        })
                    );
                }
            }

            if (answer.best_practices_gaps && answer.best_practices_gaps.length > 0) {
                elements.push(
                    new Paragraph({
                        children: [new TextRun({ text: "Best Practices Gaps:", bold: true, color: COLORS.HIGH_RISK })],
                        spacing: { before: 100 }
                    })
                );
                for (const bp of answer.best_practices_gaps) {
                    elements.push(
                        new Paragraph({
                            numbering: { reference: "bullets", level: 0 },
                            children: [new TextRun({ text: `✗ ${bp}`, color: COLORS.HIGH_RISK })]
                        })
                    );
                }
            }

            elements.push(new Paragraph({ spacing: { after: 200 } }));
        }
    }

    return elements;
}

/**
 * Create appendix
 */
function createAppendix(data) {
    return [
        new Paragraph({
            heading: HeadingLevel.HEADING_1,
            children: [new TextRun("Appendix")]
        }),
        new Paragraph({
            heading: HeadingLevel.HEADING_2,
            children: [new TextRun("About This Report")]
        }),
        new Paragraph({
            children: [
                new TextRun(
                    "This report was generated using the Well-Architected Review Automation tool. " +
                    "The analysis was performed against the AWS Well-Architected Framework using AI-powered " +
                    "inference from meeting transcripts."
                )
            ]
        }),
        new Paragraph({
            children: [
                new TextRun({
                    text: "Note: ",
                    bold: true
                }),
                new TextRun(
                    "This automated analysis should be validated by a qualified AWS Solutions Architect. " +
                    "The confidence scores indicate the reliability of each assessment based on available information."
                )
            ],
            spacing: { before: 200 }
        }),
        new Paragraph({
            heading: HeadingLevel.HEADING_2,
            children: [new TextRun("Coverage Report")]
        }),
        new Paragraph({
            children: [
                new TextRun({ text: "Overall Coverage Score: ", bold: true }),
                new TextRun(`${(data.coverage_report?.overall_coverage_score * 100 || 0).toFixed(0)}%`)
            ]
        }),
        new Paragraph({
            children: [
                new TextRun({ text: "Pillars with Coverage: ", bold: true }),
                new TextRun(data.coverage_report?.pillars_with_coverage?.join(", ") || "N/A")
            ]
        }),
        new Paragraph({
            children: [
                new TextRun({ text: "Pillars Needing More Info: ", bold: true }),
                new TextRun(data.coverage_report?.pillars_without_coverage?.join(", ") || "N/A")
            ]
        })
    ];
}

// Helper functions
function createHeaderCell(text, width) {
    return new TableCell({
        borders,
        width: { size: width, type: WidthType.DXA },
        shading: { fill: COLORS.TABLE_HEADER, type: ShadingType.CLEAR },
        margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [
            new Paragraph({
                children: [new TextRun({ text, bold: true, size: 22 })],
                alignment: AlignmentType.CENTER
            })
        ]
    });
}

function createDataCell(text, width, textColor = null) {
    const runProps = { text, size: 22 };
    if (textColor) {
        runProps.color = textColor;
        runProps.bold = true;
    }
    
    return new TableCell({
        borders,
        width: { size: width, type: WidthType.DXA },
        margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [
            new Paragraph({
                children: [new TextRun(runProps)],
                alignment: AlignmentType.CENTER
            })
        ]
    });
}

function getRiskColor(riskLevel) {
    switch (riskLevel?.toLowerCase()) {
        case 'high': return COLORS.HIGH_RISK;
        case 'medium': return COLORS.MEDIUM_RISK;
        case 'low': return COLORS.LOW_RISK;
        default: return COLORS.NOT_APPLICABLE;
    }
}

// Main execution
async function main() {
    const args = process.argv.slice(2);
    
    if (args.length < 1) {
        console.log("Usage: node report_generator.js <analysis_json_path> [output_path]");
        process.exit(1);
    }

    const inputPath = args[0];
    const outputPath = args[1] || inputPath.replace('.json', '_report.docx');

    // Read analysis data
    const analysisData = JSON.parse(fs.readFileSync(inputPath, 'utf8'));

    // Generate report
    await generateReport(analysisData, outputPath);
}

main().catch(console.error);

module.exports = { generateReport };
