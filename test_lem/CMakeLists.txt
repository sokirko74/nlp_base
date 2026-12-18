declare_cmake_min_version()

project(TestLem)

add_executable (TestLem "TestLem.cpp")

target_link_libraries(TestLem
        lemmatizer_base_lib
)

# the order of homonyms depends on the numbers of flexia models, which change after packing the dictionary,
# so the homonyms are sorted
macro (TestLemLang lang filename optional_morphan_arg)
    get_filename_component(base_name ${filename} NAME)
    # the output goes to the build folder, the sources keep only the input and the canon
    get_filename_component(out_dir ${CMAKE_CURRENT_BINARY_DIR}/${filename} DIRECTORY)
    file(MAKE_DIRECTORY ${out_dir})
    add_test(
        NAME Morphan_${lang}_${base_name}
        COMMAND TestLem --echo ${optional_morphan_arg} --no-ids --sort --forms --language ${lang}
            --input ${PROJECT_SOURCE_DIR}/${filename} --output ${CMAKE_CURRENT_BINARY_DIR}/${filename}.morph
        WORKING_DIRECTORY ${CMAKE_CURRENT_BINARY_DIR}
    )

    add_test(
        NAME Morphan_${lang}_${base_name}_cmp
        COMMAND ${CMAKE_COMMAND} -E compare_files ${CMAKE_CURRENT_BINARY_DIR}/${filename}.morph
            ${PROJECT_SOURCE_DIR}/${filename}.morph.canon
    )
    # the comparison must not run before the test that writes the file (ctest -j)
    set_tests_properties(Morphan_${lang}_${base_name}_cmp PROPERTIES DEPENDS Morphan_${lang}_${base_name})
endmacro(TestLemLang)

TestLemLang(Russian test/Russian/test.txt "")
TestLemLang(Russian test/Russian/morphan.txt --morphan)

TestLemLang(German test/German/test.txt "")
TestLemLang(German test/German/morphan.txt --morphan)

TestLemLang(English test/English/test.txt "")

add_subdirectory (test/PredictTest)

if (BUILD_DICTS)
    add_dependencies (TestLem MorphDicts)
endif()

#install (TARGETS test_lem
#	RUNTIME DESTINATION ${INSTALL_BIN_FOLDER})
