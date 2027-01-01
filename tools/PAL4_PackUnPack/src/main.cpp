#include <iostream>
#include <Windows.h>
#include <iomanip>
#include <fstream>
//#include <atlstr.h>
#include <direct.h>
#include <vector>
#include <io.h>
#include <ctime>
#include <sstream>
#include <memoryapi.h>
#include "EncDec.h"
#include"cpk.h"
#include "ProgressBar.h"
//https://github.com/yuhaoth/minilzo
//https://github.com/xurubin/PAL3CPKUnpack
//http://www.mayafei.cn/archives/440
//https://www.cnblogs.com/crz2014/p/11020662.html
//为了使用MiniLzo，首先
#include "minilzo.h"
#include <map>
//然后Header Files里添加lzocof.h，lzodefs.h，minilzo.h
//Source Files里添加minilzo.c

// 添加一个辅助函数来格式化16进制输出
string toHexString(DWORD value) {
    stringstream ss;
    ss << "0x" << std::hex << std::uppercase << value;
    return ss.str();
}

#define key "Vampire.C.J at Softstar Technology (ShangHai) Co., Ltd"
#define MaxPath 250
#define multiplier 4

//最大文件大小 1024MB
#define MAX_FILE_SIZE 1024 * 1024 * 1024


/* We want to compress the data block at 'in' with length 'IN_LEN' to
 * the block at 'out'. Because the input block may be incompressible,
 * we must provide a little more output space in case that compression
 * is not possible.
 */

//#define IN_LEN      (128*1024ul)
//#define OUT_LEN     (IN_LEN + IN_LEN / 16 + 64 + 3)
//
//static unsigned char __LZO_MMODEL in[IN_LEN];
//static unsigned char __LZO_MMODEL out[OUT_LEN];


/* Work-memory needed for compression. Allocate memory in units
 * of 'lzo_align_t' (instead of 'char') to make sure it is properly aligned.
 */

#define HEAP_ALLOC(var,size) \
    lzo_align_t __LZO_MMODEL var [ ((size) + (sizeof(lzo_align_t) - 1)) / sizeof(lzo_align_t) ]

static HEAP_ALLOC(wrkmem, LZO1X_1_MEM_COMPRESS);


/*************************************************************************
首先，打开OriginalCPK文件夹下的cpk文件，初始化
解密pIndex，得到每个db文件的_DATA_LIST，并记录
**************************************************************************/

class Logger {
private:
    ofstream logFile;
    string logPath;

public:
    Logger() {
        wchar_t buffer[MaxPath];
        GetModuleFileNameW(NULL, buffer, MaxPath);
        wstring exePath = buffer;
        string narrowExePath(exePath.begin(), exePath.end());
        logPath = narrowExePath.substr(0, narrowExePath.find_last_of("\\")) + "\\packing.log";
        //output logPath
        //cout << "日志路径: " << logPath << endl;
        logFile.open(logPath, ios::out | ios::app);
    }

    ~Logger() {
        if (logFile.is_open()) {
            logFile.close();
        }
    }

    void log(const string& message) {
        if (!logFile.is_open()) return;

        time_t now = time(nullptr);
        tm* localTime = localtime(&now);
        char timeStr[100];
        strftime(timeStr, sizeof(timeStr), "%Y-%m-%d %H:%M:%S", localTime);

        logFile << "[" << timeStr << "] " << message << endl;
        //cout << "[" << timeStr << "] " << message << endl;
    }

	void printLogPath(){
		wchar_t buffer[MaxPath];
        GetModuleFileNameW(NULL, buffer, MaxPath);
        wstring exePath = buffer;
        string narrowExePath(exePath.begin(), exePath.end());
        logPath = narrowExePath.substr(0, narrowExePath.find_last_of("\\")) + "\\packing.log";
	}
};
Logger logger;

void PackCPK() {
	
	//cout << "Initialize MiniLzo" << endl;
	logger.printLogPath();
	if (lzo_init() != LZO_E_OK)//
	{
		printf("internal error - lzo_init() failed !!!\n");
		printf("(this usually indicates a compiler bug - try recompiling\nwithout optimizations, and enable '-DLZO_DEBUG' for diagnostics)\n");
		system("pause");
		return;
	}

	//cout << "Initialize FileDir" << endl;
	FileDir fileDir;
	if (!fileDir.Init())
	{
		system("pause");
		return;
	}
	//init all the file info
	//now, fileDir.cpk contains info about the original cpk file
	//fileDir.resFiles is a list of all the db files that need to be compressed
	//fileDir.cpkSize is the size of the originalcpk file, which can be a param in virtual alloc func

	//the following buffers are reserved for MiniLzo compress
	cout << "Initialize buffers" << endl;
	BYTE* inputBuffer = (BYTE*)VirtualAlloc(0, MAX_FILE_SIZE, MEM_COMMIT, PAGE_EXECUTE_READWRITE);
	// 确保buffer是4字节对齐的
	if ((DWORD)inputBuffer % 4 != 0) {
		inputBuffer = (BYTE*)(((DWORD)inputBuffer + 3) & ~3);
	}
	BYTE* outputBuffer = (BYTE*)VirtualAlloc(0, MAX_FILE_SIZE, MEM_COMMIT, PAGE_EXECUTE_READWRITE);
	// 确保buffer是4字节对齐的
	if ((DWORD)outputBuffer % 4 != 0) {
		outputBuffer = (BYTE*)(((DWORD)outputBuffer + 3) & ~3);
	}
	//for each db file in the resFiles list, compress the db file, write to the output cpk.
	CPK cpkPack;//original file
	if (GetFileAttributesA(fileDir.outFile.c_str()) == INVALID_FILE_ATTRIBUTES)//if output file doesn't exist, import original cpk
	{
		cpkPack.initImport(fileDir.cpk.fullName.c_str());
		cout << "导入原始CPK" << endl;
	}
	else//else import the patched cpk (output cpk) in base folder
	{
		cpkPack.initImport(fileDir.outFile.c_str());
		cout << "导入已打包的CPK" << endl;
	}
	cpkPack.dbInit();
	cout << "开始打包" << endl;
	//1. 预先计算最大可能需要的空间

	DWORD maxPossibleSize = cpkPack.headInfo->_0CdwFileSize;
	for (size_t i = 0; i < fileDir.resFiles.size(); i++) {
		string compressedFullName = fileDir.resFiles[i].fullName;
		DWORD originalSize = GetFileSize(compressedFullName);
		// 假设最大压缩率为1:1，预留足够空间
		maxPossibleSize += originalSize;
	}

	//2. 一次性分配足够大的内存
	BYTE* newPackBuffer = (BYTE*)VirtualAlloc(0, maxPossibleSize, MEM_COMMIT, PAGE_READWRITE);
	if (!newPackBuffer) {
		cout << "错误: 内存分配失败!" << endl;
		return;
	}
	// 确保buffer是4字节对齐的
	if ((DWORD)newPackBuffer % 4 != 0) {
		newPackBuffer = (BYTE*)(((DWORD)newPackBuffer + 3) & ~3);
	}

	//3. 初始化复制原始数据，后续不再使用cpkPack.buffer
	memcpy(newPackBuffer, cpkPack.buffer, cpkPack.headInfo->_0CdwFileSize);
	logger.log("初始化复制原始数据,大小为:" + to_string(cpkPack.headInfo->_0CdwFileSize));
	DWORD currentFileSize = cpkPack.headInfo->_0CdwFileSize;

	//4. 遍历等待替换的文件
	cout << "开始处理文件..." << endl;
	int totalFiles = fileDir.resFiles.size();
	int processedFiles = 0;
	ProgressBar progressBar;

	for (size_t i = 0; i < fileDir.resFiles.size(); i++) {
		// 更新进度条
		processedFiles++;
		float progress = (float)processedFiles / totalFiles;
		
		// 使用ProgressBar类更新进度
		progressBar.update(progress, processedFiles, totalFiles, fileDir.resFiles[i].fileName);

		string compressedFileName = fileDir.resFiles[i].fileName;
		string compressedFullName = fileDir.resFiles[i].fullName;
		string compressedNameWithDir = fileDir.resFiles[i].nameWithDir;
		DWORD in_len;  // 原始文件大小
		DWORD out_len; // 压缩后文件大小
		//memset(inputBuffer, 0, MAX_FILE_SIZE);
		//memset(outputBuffer, 0, MAX_FILE_SIZE);
		CompressData(compressedFullName, inputBuffer, outputBuffer, in_len, out_len);
		//验证inputbuffer
		logger.log("压缩文件: " + compressedNameWithDir + ", 压缩前大小:" + to_string(in_len) + ", 压缩后大小:" + to_string(out_len));
		
		if (out_len == 0) {
			cout << "错误: 压缩失败!" << endl;
			VirtualFree(newPackBuffer, 0, MEM_RELEASE);
			return;
		}

		//5. 查找并替换文件
		bool found = false;
		
		for (size_t j = 0; j < cpkPack.dbnum; j++) {
			if (cpkPack.pdb[j].isDir) continue;
			
			if (cpkPack.pdb[j].nameWithDir == compressedNameWithDir) {
				found = true;
				logger.log("找到数据包中对应文件: " + compressedNameWithDir);
				
				_DATA_LIST* pFileIndexing = cpkPack.pdb[j].pdataList;
				bool keepRawStorage = (pFileIndexing->LzoSize == pFileIndexing->FileSize);
				DWORD storedSize = out_len;
				BYTE* storedBuffer = outputBuffer;
				if (keepRawStorage) {
					storedSize = in_len;
					storedBuffer = inputBuffer;
				}
				//记录原始索引大小和实际写入大小
				logger.log("索引记录大小:" + to_string(pFileIndexing->LzoSize) + ", 文件大小:" + to_string(pFileIndexing->FileSize) + ", 实际写入大小:" + to_string(storedSize));
				
				
				//7. 计算需要移动的数据大小
				// 计算从当前文件结束位置到文件末尾的数据大小
				DWORD size_change = storedSize - pFileIndexing->LzoSize;//新压缩的数据大小和原版压缩的数据比大小
				DWORD cpkFileEnd = pFileIndexing->Offset + pFileIndexing->LzoSize;
				DWORD newFileEnd = pFileIndexing->Offset + storedSize;
				DWORD dataToMove = currentFileSize - cpkFileEnd;

				
				// 记录调试信息
				logger.log("当前文件结束位置:" + toHexString(cpkFileEnd) +
					", 需要移动的数据大小: " + to_string(dataToMove));
				//新文件结束位置
				logger.log("新文件结束位置:" + toHexString(newFileEnd));
				
				//8. 移动后续数据
				if (dataToMove > 0) {
					// 检查目标位置是否在有效范围内
					if (newFileEnd + dataToMove > maxPossibleSize) {
						cout << "错误: 内存访问越界! 文件: " << compressedNameWithDir << endl;
						VirtualFree(newPackBuffer, 0, MEM_RELEASE);
						return;
					}
					
					// 记录调试信息
					logger.log("移动数据: 从 " + toHexString(cpkFileEnd) + 
						" 到 " + toHexString(newFileEnd) + 
						", 大小:" + to_string(dataToMove));
					
					// 使用memmove安全地移动数据
					memmove(
						newPackBuffer + newFileEnd,
						newPackBuffer + cpkFileEnd,
						dataToMove
					);
				}
				
				//9. 复制新数据
				// 检查目标位置是否在有效范围内
				if (pFileIndexing->Offset + storedSize > maxPossibleSize) {
					cout << "错误: 内存访问越界! 文件: " << compressedNameWithDir << endl;
					VirtualFree(newPackBuffer, 0, MEM_RELEASE);
					return;
				}
				
				// 检查源数据是否有效
				if (storedSize > 0 && storedBuffer != nullptr) {
					// 记录调试信息
					logger.log("复制新数据: 到 " + toHexString(pFileIndexing->Offset) + 
						", 大小:" + to_string(storedSize));
					
					memcpy(
						newPackBuffer + pFileIndexing->Offset,
						storedBuffer,
						storedSize
					);
				} else {
					cout << "错误: 无效的压缩数据! 文件: " << compressedNameWithDir << endl;
					VirtualFree(newPackBuffer, 0, MEM_RELEASE);
					return;
				}
				//更新indexing
				//索引需要修改3个参数
				//1.文件头那里的总体文件大小，需要加上offset，即：database.headInfo->_0CdwFileSize += offset;
				//2.解密后的pIndex里对应的_DATA_LIST，修改解压后大小，修改解压前大小
				//3.解密后的pIndex里，自此往后所有的_DATA_LIST的文件位置都要调整，即_DATA_LIST.Offset += offset;

				pFileIndexing->LzoSize = storedSize;
				pFileIndexing->FileSize = in_len;
				
				//10. 更新后续文件的偏移量
				for (size_t k = j + 1; k < cpkPack.dbnum; k++) {
					cpkPack.pdb[k].pdataList->Offset += size_change;
				}
				
				//11. 更新当前文件大小
				currentFileSize += size_change;
				cpkPack.headInfo->_0CdwFileSize = currentFileSize;
				
				// 记录调试信息
				logger.log("更新文件大小:" + to_string(currentFileSize) + 
					", 偏移量:" + to_string(size_change));
				
				//break;
			}
		}
		
		if (!found) {
			cout << "警告: 未找到文件 " << compressedNameWithDir << " 在CPK中" << endl;
			logger.log("警告: 未找到文件 " + compressedNameWithDir + " 在CPK中");
		}
	}

	// 完成进度条
	progressBar.complete(totalFiles);

	//从cpkPackbuffer拷贝更新过的header
	memcpy(newPackBuffer, cpkPack.buffer, cpkPack.headInfo->_04dwDataSeek);
	//从cpkPackbuffer拷贝更新过的索引
	//DWORD indexSize =cpkPack.headInfo->_04dwDataSeek -  cpkPack.headInfo->_03dwIndexSeek;
	//memcpy(newPackBuffer + cpkPack.headInfo->_03dwIndexSeek, cpkPack.buffer + cpkPack.headInfo->_03dwIndexSeek,indexSize);
				

	//12. 加密索引并写入文件
	DWORD* pindex = (DWORD*)(newPackBuffer + cpkPack.headInfo->_03dwIndexSeek);
	EncIndex(pindex, 0x400, (DWORD*)key);

	//13. 写入输出文件
	ofstream outputfile;
	outputfile.open(fileDir.outFile, ios_base::binary);
	if (!outputfile.is_open()) {
		cout << "错误: 无法创建输出文件!" << endl;
		VirtualFree(newPackBuffer, 0, MEM_RELEASE);
		return;
	}
	
	cout << "写入output文件:" << fileDir.outFile << endl;
	//直接将newPackBuffer写入outputfile
	outputfile.write((char*)newPackBuffer, currentFileSize);
	outputfile.close();
	
	// 记录最终文件大小
	logger.log("最终文件大小:" + to_string(currentFileSize));




	VirtualFree(newPackBuffer, 0, MEM_RELEASE);




	VirtualFree(inputBuffer, 0, MEM_RELEASE);
	VirtualFree(outputBuffer, 0, MEM_RELEASE);
	cout << "Done!" << endl;
	cout << "Please start your finale!" << endl;
	//system("pause");
}

class UnpackFileDir {
public:
    string cur_Path;
    string cpk_Path;
    string unpack_Path;
    vector<FILEINFO> cpkFiles;  // 存储所有CPK文件

    bool Init() {
        Logger logger;
        wchar_t buffer[MaxPath];
        GetModuleFileNameW(NULL, buffer, MaxPath);
        wstring exePath = buffer;
        cur_Path = string(exePath.begin(), exePath.end()).substr(0, exePath.find_last_of(L"\\"));
        cpk_Path = cur_Path + "\\OriginalCPK";
        unpack_Path = cur_Path + "\\Decompressed";  // 修改为Decompressed目录
        
        cout << "当前路径: " << cur_Path << endl;
        
        // 获取所有CPK文件，包括子目录中的文件
        vector<string> fileFullNames;
        GetFilesInDir(cpk_Path, fileFullNames, true);  // 启用递归搜索
        
        if (fileFullNames.empty()) {
            cout << "原始CPK路径: " << cpk_Path << endl;
            cout << "错误: 无法找到任何CPK文件" << endl;
            return false;
        }
        
        // 初始化每个CPK文件的信息
        for (const auto& fullName : fileFullNames) {
            if (fullName.substr(fullName.length() - 4) == ".cpk") {
                FILEINFO cpkFile;
                cpkFile.fullName = fullName;
                cpkFile.fileName = GetFileNameFromFullName(fullName);
                
                // 计算相对于OriginalCPK目录的路径
                string relativePath = fullName.substr(cpk_Path.length());
                if (!relativePath.empty() && relativePath[0] == '\\') {
                    relativePath = relativePath.substr(1);
                }
                // 移除文件名，只保留目录路径
                size_t lastSlash = relativePath.find_last_of("\\");
                if (lastSlash != string::npos) {
                    relativePath = relativePath.substr(0, lastSlash);
                } else {
                    relativePath = "";
                }
                cpkFile.nameWithDir = relativePath;
                
                cpkFiles.push_back(cpkFile);
            }
        }
        
        if (cpkFiles.empty()) {
            cout << "错误: 没有找到任何.cpk文件" << endl;
            return false;
        }
        
        cout << "找到 " << cpkFiles.size() << " 个CPK文件" << endl;
        return true;
    }
};

void UnpackCPK() {
    cout << "Initialize MiniLzo" << endl;
    logger.printLogPath();
    if (lzo_init() != LZO_E_OK) {
        printf("internal error - lzo_init() failed !!!\n");
        printf("(this usually indicates a compiler bug - try recompiling\nwithout optimizations, and enable '-DLZO_DEBUG' for diagnostics)\n");
        system("pause");
        return;
    }

    // 初始化解包文件目录
    UnpackFileDir unpackDir;
    if (!unpackDir.Init()) {
        system("pause");
        return;
    }

    // 创建主解包目录
    if (_mkdir(unpackDir.unpack_Path.c_str()) != 0 && errno != EEXIST) {
        cout << "错误: 无法创建解包目录" << endl;
        return;
    }

    // 遍历处理每个CPK文件
    for (const auto& cpkFile : unpackDir.cpkFiles) {
        cout << "\n开始处理CPK文件: " << cpkFile.fileName << endl;
        
        // 构建完整的解包路径，保持原始目录结构
        string cpkUnpackPath = unpackDir.unpack_Path;
        if (!cpkFile.nameWithDir.empty()) {
            // 创建所有必要的子目录
            string currentPath = unpackDir.unpack_Path;
            stringstream ss(cpkFile.nameWithDir);
            string dir;
            while (getline(ss, dir, '\\')) {
                currentPath += "\\" + dir;
                if (_mkdir(currentPath.c_str()) != 0 && errno != EEXIST) {
                    cout << "错误: 无法创建目录 " << currentPath << endl;
                    continue;
                }
            }
            cpkUnpackPath = currentPath;
        }
        
        // 为CPK文件创建解包目录
        string cpkName = cpkFile.fileName.substr(0, cpkFile.fileName.length() - 4);
        cpkUnpackPath += "\\" + cpkName;
        if (_mkdir(cpkUnpackPath.c_str()) != 0 && errno != EEXIST) {
            cout << "错误: 无法创建CPK解包目录 " << cpkUnpackPath << endl;
            continue;
        }

        // 导入CPK文件
        CPK cpkUnpack;
        cpkUnpack.initImport(cpkFile.fullName.c_str());
        cout << "导入CPK文件" << endl;
        cpkUnpack.dbInit();
        cout << "开始解包" << endl;

        // 遍历所有文件
        cout << "开始处理文件..." << endl;
        int totalFiles = cpkUnpack.dbnum;
        int processedFiles = 0;
        ProgressBar progressBar;

        for (size_t i = 0; i < cpkUnpack.dbnum; i++) {
            // 更新进度条
            processedFiles++;
            float progress = (float)processedFiles / totalFiles;
            
            // 使用ProgressBar类更新进度
            progressBar.update(progress, processedFiles, totalFiles, cpkUnpack.pdb[i].nameWithDir);

            if (cpkUnpack.pdb[i].isDir) {
                // 创建目录
                string dirPath = cpkUnpackPath + "\\" + cpkUnpack.pdb[i].nameWithDir;
                if (_mkdir(dirPath.c_str()) != 0 && errno != EEXIST) {
                    cout << "\n警告: 无法创建目录 " << dirPath << endl;
                }
                continue;
            }

            // 解压文件
            _DATA_LIST* pFileIndexing = cpkUnpack.pdb[i].pdataList;
            if (pFileIndexing->LzoSize == 0) {
                continue; // 跳过空文件
            }

            // 创建文件路径
            string filePath = cpkUnpackPath + "\\" + cpkUnpack.pdb[i].nameWithDir;
            string dirPath = filePath.substr(0, filePath.find_last_of("\\"));
            if (_mkdir(dirPath.c_str()) != 0 && errno != EEXIST) {
                cout << "\n警告: 无法创建目录 " << dirPath << endl;
            }

            // 为每个文件分配独立的缓冲区，确保16字节对齐
            // 检查文件大小是否合理
            if (pFileIndexing->LzoSize > MAX_FILE_SIZE || pFileIndexing->FileSize > MAX_FILE_SIZE) {
                cout << "\n错误: 文件大小超出限制 " << cpkUnpack.pdb[i].nameWithDir << endl;
                logger.log("文件大小超限: " + cpkUnpack.pdb[i].nameWithDir + 
                          ", 压缩大小: " + to_string(pFileIndexing->LzoSize) + 
                          ", 预期大小: " + to_string(pFileIndexing->FileSize));
                continue;
            }

            // 为压缩数据增加安全边界，使用较大的对齐值
            DWORD paddedInputSize = ((pFileIndexing->LzoSize + 4095) & ~4095) + 4096;  // 4KB对齐并额外添加4KB缓冲
            BYTE* inputBuffer = NULL;
            
            // 尝试分配内存，如果失败则重试
            for (int retryCount = 0; retryCount < 3; retryCount++) {
                inputBuffer = (BYTE*)VirtualAlloc(NULL, paddedInputSize, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
                if (inputBuffer != NULL) break;
                Sleep(100); // 等待100ms后重试
            }

            if (!inputBuffer) {
                cout << "\n错误: 无法分配输入缓冲区 " << cpkUnpack.pdb[i].nameWithDir << endl;
                logger.log("内存分配失败(输入): " + cpkUnpack.pdb[i].nameWithDir + 
                          ", 请求大小: " + to_string(paddedInputSize));
                continue;
            }

            // 为输出缓冲区分配更大的空间，预留4倍大小作为安全裕度
            DWORD estimatedMaxSize = ((pFileIndexing->FileSize * 4 + 4095) & ~4095) + 4096;
            BYTE* outputBuffer = NULL;
            
            // 尝试分配内存，如果失败则重试
            for (int retryCount = 0; retryCount < 3; retryCount++) {
                outputBuffer = (BYTE*)VirtualAlloc(NULL, estimatedMaxSize, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
                if (outputBuffer != NULL) break;
                Sleep(100); // 等待100ms后重试
            }

            if (!outputBuffer) {
                cout << "\n错误: 无法分配输出缓冲区 " << cpkUnpack.pdb[i].nameWithDir << endl;
                logger.log("内存分配失败(输出): " + cpkUnpack.pdb[i].nameWithDir + 
                          ", 请求大小: " + to_string(estimatedMaxSize));
                VirtualFree(inputBuffer, 0, MEM_RELEASE);
                continue;
            }

            // 检查源数据范围是否有效
            if (pFileIndexing->Offset + pFileIndexing->LzoSize > cpkUnpack.headInfo->_0CdwFileSize) {
                cout << "\n错误: 压缩数据超出文件范围 " << cpkUnpack.pdb[i].nameWithDir << endl;
                logger.log("数据范围错误: 偏移量=" + toHexString(pFileIndexing->Offset) + 
                          ", 压缩大小=" + to_string(pFileIndexing->LzoSize) + 
                          ", 文件大小=" + to_string(cpkUnpack.headInfo->_0CdwFileSize));
                VirtualFree(inputBuffer, 0, MEM_RELEASE);
                VirtualFree(outputBuffer, 0, MEM_RELEASE);
                continue;
            }

            // 复制压缩数据到输入缓冲区，并清零padding区域
            DWORD checkSum = 0;  // 将checkSum声明移到try块外面
            try {
                ZeroMemory(inputBuffer, paddedInputSize);  // 清零整个缓冲区
                memcpy(inputBuffer, cpkUnpack.buffer + pFileIndexing->Offset, pFileIndexing->LzoSize);
                
                // 验证数据完整性
                for (DWORD j = 0; j < pFileIndexing->LzoSize; j++) {
                    checkSum += inputBuffer[j];
                }
                logger.log("数据校验和: " + toHexString(checkSum) + 
                          ", 输入缓冲区: " + toHexString((DWORD)inputBuffer) + 
                          ", 输出缓冲区: " + toHexString((DWORD)outputBuffer));
                
            } catch (...) {
                cout << "\n错误: 复制压缩数据时发生异常 " << cpkUnpack.pdb[i].nameWithDir << endl;
                VirtualFree(inputBuffer, 0, MEM_RELEASE);
                VirtualFree(outputBuffer, 0, MEM_RELEASE);
                continue;
            }

            // 清零输出缓冲区
            ZeroMemory(outputBuffer, estimatedMaxSize);

            // 定义输出大小变量
            lzo_uint out_len = 0;

            // 检查是否为未压缩文件（解压前后大小相同）
            if (pFileIndexing->LzoSize == pFileIndexing->FileSize) {
                // 未压缩文件，直接拷贝数据
                logger.log("检测到未压缩文件: " + cpkUnpack.pdb[i].nameWithDir + 
                           ", 文件大小: " + to_string(pFileIndexing->FileSize));
                
                // 直接复制数据到输出缓冲区
                memcpy(outputBuffer, inputBuffer, pFileIndexing->FileSize);
                out_len = pFileIndexing->FileSize;
                
                // 记录处理结果
                logger.log("未压缩文件直接复制: " + cpkUnpack.pdb[i].nameWithDir + 
                           ", 大小: " + to_string(out_len));
            } else {
                // 常规压缩文件，进行解压操作
                out_len = estimatedMaxSize;
                int r = lzo1x_decompress_safe(
                    inputBuffer,
                    pFileIndexing->LzoSize,
                    outputBuffer,
                    &out_len,
                    NULL
                );

                if (r != LZO_E_OK) {
                    cout << "\n错误: 解压失败 " << cpkUnpack.pdb[i].nameWithDir 
                         << " (错误码: " << r << ")" << endl;
                    
                    // 输出详细的错误信息
                    string errorType;
                    switch (r) {
                        case -1: errorType = "LZO_E_ERROR"; break;
                        case -2: errorType = "LZO_E_OUT_OF_MEMORY"; break;
                        case -3: errorType = "LZO_E_NOT_COMPRESSIBLE"; break;
                        case -4: errorType = "LZO_E_INPUT_OVERRUN"; break;
                        case -5: errorType = "LZO_E_OUTPUT_OVERRUN"; break;
                        case -6: errorType = "LZO_E_LOOKBEHIND_OVERRUN"; break;
                        case -7: errorType = "LZO_E_EOF_NOT_FOUND"; break;
                        case -8: errorType = "LZO_E_INPUT_NOT_CONSUMED"; break;
                        default: errorType = "Unknown error"; break;
                    }
                    
                    logger.log("解压失败: " + cpkUnpack.pdb[i].nameWithDir + 
                              "\n错误类型: " + errorType +
                              "\n错误码: " + to_string(r) +
                              "\n压缩大小: " + to_string(pFileIndexing->LzoSize) +
                              "\n预期大小: " + to_string(pFileIndexing->FileSize) +
                              "\n输入缓冲区: " + toHexString((DWORD)inputBuffer) +
                              "\n输出缓冲区: " + toHexString((DWORD)outputBuffer) +
                              "\n数据偏移: " + toHexString(pFileIndexing->Offset) +
                              "\n校验和: " + toHexString(checkSum));
                    
                    VirtualFree(inputBuffer, 0, MEM_RELEASE);
                    VirtualFree(outputBuffer, 0, MEM_RELEASE);
                    continue;
                }
            }

            // 验证解压后的大小并输出警告
            if (out_len > estimatedMaxSize) {
                cout << "\n错误: 解压后大小超过缓冲区 " << cpkUnpack.pdb[i].nameWithDir << endl;
                VirtualFree(inputBuffer, 0, MEM_RELEASE);
                VirtualFree(outputBuffer, 0, MEM_RELEASE);
                continue;
            }

            if (out_len != pFileIndexing->FileSize) {
                cout << "\n警告: " << cpkUnpack.pdb[i].nameWithDir 
                     << " 解压后大小与记录不符"
                     << "\n预期大小: " << pFileIndexing->FileSize 
                     << " 字节"
                     << "\n实际大小: " << out_len 
                     << " 字节" << endl;
                logger.log("文件大小不匹配: " + cpkUnpack.pdb[i].nameWithDir + 
                          ", 预期: " + to_string(pFileIndexing->FileSize) + 
                          ", 实际: " + to_string(out_len));
            }

            // 写入文件
            try {
                ofstream outFile(filePath, ios::binary);
                if (!outFile.is_open()) {
                    cout << "\n错误: 无法创建文件 " << filePath << endl;
                    VirtualFree(inputBuffer, 0, MEM_RELEASE);
                    VirtualFree(outputBuffer, 0, MEM_RELEASE);
                    continue;
                }

                outFile.write((char*)outputBuffer, out_len);
                outFile.close();

                logger.log("解压文件成功: " + cpkUnpack.pdb[i].nameWithDir + 
                          ", 压缩大小:" + to_string(pFileIndexing->LzoSize) + 
                          ", 解压大小:" + to_string(out_len));
            } catch (...) {
                cout << "\n错误: 写入文件时发生异常 " << filePath << endl;
                VirtualFree(inputBuffer, 0, MEM_RELEASE);
                VirtualFree(outputBuffer, 0, MEM_RELEASE);
                continue;
            }

            // 释放当前文件的缓冲区
            VirtualFree(inputBuffer, 0, MEM_RELEASE);
            VirtualFree(outputBuffer, 0, MEM_RELEASE);
        }

        // 完成进度条
        progressBar.complete(totalFiles);

        cout << "CPK文件 " << cpkFile.fileName << " 解包完成！文件已保存到 " << cpkUnpackPath << " 目录" << endl;
    }

    cout << "\n所有CPK文件解包完成！" << endl;
    system("pause");
}

int main()
{
	cout << "++++++++++++++++++++++++++++++++++++++++++++++++++" << endl;
	cout << "PAL4 Packing by geleisisisi" << endl;
	cout << "Modified by betesla" << endl;
	cout << "version: 0.3 compiled @ 2025-04-20" << endl;
	cout << "++++++++++++++++++++++++++++++++++++++++++++++++++" << endl;
	while (true) {
		cout << "==========================================" << endl;
		cout << "PAL4 CPK工具" << endl;
		cout << "请选择功能：" << endl;
		cout << "1. 打包 (Pack)" << endl;
		cout << "2. 解包 (Unpack)" << endl;
		cout << "3. 退出" << endl;
		cout << "==========================================" << endl;
		
		int choice;
		cin >> choice;
		
		switch (choice) {
			case 1:
				PackCPK();
				break;
			case 2:
				UnpackCPK();
				break;
			case 3:
				return 0;
			default:
				cout << "无效的选择，请重新输入" << endl;
				break;
		}
	}
	
	return 0;
}

void SetFileSeekBnry(ifstream& file, DWORD offet) {
	file.seekg(offet, ios::beg);
	return;
}
void SetFileSeekBnry(ofstream& file, DWORD offet) {
	file.seekp(offet, ios::beg);
	return;
}

QWORD GetFileSizeBnry(ifstream& file) {
	QWORD backup = file.tellg();//get the current position in the stream
	file.seekg(0, ios::beg);//set position to the beginning of the file
	QWORD beg = file.tellg();
	file.seekg(0, ios::end);//set position to the end of the file
	QWORD end = file.tellg();
	SetFileSeekBnry(file, backup);//restore postion to the backup point
	return (end - beg);
}
QWORD GetFileSizeBnry(ofstream& file) {
	QWORD backup = file.tellp();
	file.seekp(0, ios::beg);
	QWORD beg = file.tellp();
	file.seekp(0, ios::end);
	QWORD end = file.tellp();
	SetFileSeekBnry(file, backup);
	return (end - beg);
}


//Dst=即将写入文件，Dst_beg=Dst开始写入地址(-1=从当前位置写入),Src=被copy的文件，Src_beg=Src起始地址(-1=从当前位置读取)，Src_end=Src最后写入的地址(=-1读到尾部)
DWORD CopyFile2FileBnry(ofstream& Dst, QWORD Dst_beg, ifstream& Src, QWORD Src_beg, QWORD Src_end) {
	//返回值是写入的字节总数,且dst的seek会自然增长,但是src的seek固定不变	
	if (Src_end == -1) {
		Src_end = GetFileSizeBnry(Src) - 1;
	}
	if (Dst_beg != -1) {
		SetFileSeekBnry(Dst, Dst_beg);
	}
	int rstr = Src.tellg();
	if (Src_beg != -1)
	{
		SetFileSeekBnry(Src, Src_beg);
	}
	DWORD size = Src_end + 1 - Src_beg;
	char* buffer = new char[size];
	Src.read(buffer, size);
	Dst.write(buffer, size);
	SetFileSeekBnry(Src, rstr);
	delete[] buffer;
	buffer = nullptr;
	return size;
}

//Dst=即将写入文件，Dst_beg=Dst开始写入地址(-1=从当前位置写入)，Src=被copy的buffer，size=buffer size
DWORD CopyBuffer2FileBnry(ofstream& Dst, QWORD Dst_beg, BYTE* Src, QWORD size) {

	if (Dst_beg != -1)
	{
		SetFileSeekBnry(Dst, Dst_beg);
	}
	Dst.write((char*)Src, size);
	return size;
}

//Dst=即将写入的buffer，Src=被copy的文件，Src_beg=copy的起始地址(-1=从当前位置开始)，Src_end=copy的最后一个地址(-1=一直到尾部)
DWORD CopyFile2BufferBnry(BYTE* Dst, ifstream& Src, QWORD Src_beg, QWORD Src_end) {

	int backup = Src.tellg();
	if (Src_beg != -1)
	{
		SetFileSeekBnry(Src, Src_beg);
	}
	if (Src_end == -1)
	{
		Src_end = GetFileSizeBnry(Src) - 1;
	}

	DWORD size = Src_end + 1 - Src.tellg();
	Src.read((char*)Dst, size);
	SetFileSeekBnry(Src, backup);
	return size;
}


void CPK::initImport(const char* filename)
{
	//先打开文档
	ifstream in;
	in.open(filename, ios_base::binary);
	DWORD fileSize = GetFileSizeBnry(in);
	logger.log("读取cpk文件大小:" + to_string(fileSize));
	buffer = (BYTE*)VirtualAlloc(0,fileSize, MEM_COMMIT, PAGE_EXECUTE_READWRITE);
	CopyFile2BufferBnry(buffer, in, 0, -1);
	in.close();
	headInfo = (_HEADERINFO*)buffer;
	pIndex = (DWORD*)(buffer + headInfo->_03dwIndexSeek);//压缩数据地址= buffer地址+数据起始偏移
	pFileSize = (DWORD*)&(headInfo->_0CdwFileSize);//储存文件大小的地址（指针）
	logger.log("记录中的pFileSize:" + to_string(*pFileSize));

}

void CPK::dbInit() {
	if (headInfo == nullptr) return;
	//dec index
	DecIndex(pIndex, 0x400, (DWORD*)key);
	//解密pIndex
	//解密后的pIndex由多个_DATA_LIST组成，个数=被压缩的db文件个数
	//每个_DATA_LIST占据0X20的大小
	dbnum = headInfo->_06dwFileNum;
	pdb = new DBINFO[dbnum];
	SORT_PARAM* sortParam = new SORT_PARAM[dbnum];
   
	// 创建文件夹映射表
	std::map<DWORD, std::string> folderMap;
	// 同时创建父子关系映射
	std::map<DWORD, DWORD> parentMap;
	
	logger.log("遍历cpk包");
	// 首先遍历所有节点，找出文件夹并存储其信息
	logger.log("开始遍历所有节点，找出文件夹并存储其信息");
	for (size_t i = 0; i < dbnum; i++)
	{
		_DATA_LIST* dataList = (_DATA_LIST*)((BYTE*)pIndex + 0x20 * i);
		if (dataList->Rev2 == FILETYPE_FOLDER) // 文件夹
		{
			// 获取文件名
			char* name = (char*)(dataList->Offset + dataList->LzoSize + buffer);
			// 记录文件夹VID和名称
			folderMap[dataList->VID] = std::string(name);
			// 记录父子关系
			parentMap[dataList->VID] = dataList->ParentVID;
		}
	}
	
	// 构建完整的文件夹路径映射
	std::map<DWORD, std::string> fullPathMap;
	for (auto& folder : folderMap)
	{
		DWORD vid = folder.first;
		std::string fullPath = folder.second;
		
		// 向上追溯父文件夹构建完整路径
		DWORD parentVID = parentMap[vid];
		while (parentVID != 0 && folderMap.find(parentVID) != folderMap.end())
		{
			fullPath = folderMap[parentVID] + "\\" + fullPath;
			parentVID = parentMap[parentVID];
		}
		
		fullPathMap[vid] = fullPath;
		logger.log("文件夹路径: VID=" + to_string(vid) + ", 路径=" + fullPath);
	}

	//create and sort db by seek
	for (size_t i = 0; i < dbnum; i++)
	{
		sortParam[i].index = i;
		//BYTE* temp2 = (BYTE*)(&pIndex[0]);
		//temp2 += (0xC + 0x20 * i);

		sortParam[i].offset = *(DWORD*)((BYTE*)(pIndex)+(0xC + 0x20 * i));
		//对于每一个被压缩的.db文件来说，offset = 该压缩的数据位置 - CPK文件头,储存在解密后的pIndex里。
		//第一个.db文件的offset = [pIndex + C],
		//第二个.db文件的offset = [pIndex + C + 20],
		//第三个.db文件的offset = [pIndex + C + 40],以此类推
	}
	InsertSort(sortParam, dbnum);//sort sortParam by its offset
	for (size_t i = 0; i < dbnum; i++)
	{
		pdb[i].originalIndex = sortParam[i].index;
		pdb[i].pdataList = (_DATA_LIST*)((BYTE*)pIndex + 0x20 * sortParam[i].index);
		pdb[i].beg = (DWORD)(pdb[i].pdataList->Offset);
		pdb[i].size = (DWORD)(pdb[i].pdataList->LzoSize);
		pdb[i].end = (DWORD)(pdb[i].beg + pdb[i].size - 0x1);
		pdb[i].name = (char*)(pdb[i].end + 0x1 + buffer);//压缩数据结束后紧跟着的就是改数据所属的文件名
		//判断是否是文件夹
		if(pdb[i].pdataList->Rev2 == FILETYPE_FOLDER)
			pdb[i].isDir = true;
		else
			pdb[i].isDir = false;
		
		// 设置完整路径
		if (pdb[i].isDir)
		{
			// 如果是文件夹，直接使用fullPathMap中的完整路径
			if (fullPathMap.find(pdb[i].pdataList->VID) != fullPathMap.end())
			{
				pdb[i].nameWithDir = fullPathMap[pdb[i].pdataList->VID];
			}
			else
			{
				pdb[i].nameWithDir = std::string(pdb[i].name);
			}
		}
		else // 如果是文件
		{
			DWORD parentVID = pdb[i].pdataList->ParentVID;
			if (fullPathMap.find(parentVID) != fullPathMap.end())
			{
				// 使用完整的父文件夹路径
				pdb[i].nameWithDir = fullPathMap[parentVID] + "\\" + std::string(pdb[i].name);
				logger.log("文件完整路径: " + pdb[i].nameWithDir);
			}
			else if (folderMap.find(parentVID) != folderMap.end())
			{
				// 如果只有单层文件夹
				pdb[i].nameWithDir = folderMap[parentVID] + "\\" + std::string(pdb[i].name);
			}
			else
			{
				// 没有找到父文件夹，直接使用文件名
				pdb[i].nameWithDir = std::string(pdb[i].name);
			}
		}
	}

	//additional calculation
	//residual = *pFileSize - 1 - (pdb[dbnum - 1].end + pdb[dbnum - 1].name.GetLength());

	delete[]sortParam;
	sortParam = nullptr;
}

bool FileDir::Init() 
{
	Logger logger;
	wchar_t buffer[MaxPath];
	GetModuleFileNameW(NULL, buffer, MaxPath);
	wstring exePath = buffer;
	cur_Path = string(exePath.begin(), exePath.end()).substr(0, exePath.find_last_of(L"\\"));
	cpk_Path = cur_Path + "\\OriginalCPK";
	db_Path = cur_Path + "\\ToBeCompressed";
	//output cur_Path
	cout << "当前路径: " << cur_Path << endl;
	GetOneFileInDir(cpk_Path,cpk.fullName);//get the only file in OriginalCPK folder
	if (cpk.fullName.length() == 0)
	{
		//output cpkpath
		cout << "原始CPK路径: " << cpk_Path << endl;
		cout << "ERROR: 无法找到原始CPK文件" << endl;
		return false;
	}
	outFile =  cpk.fileName = GetFileNameFromFullName(cpk.fullName);//init cpk
	outFile = cur_Path + "\\" + outFile;
	cpkSize = GetFileSize(cpk.fullName);
	

	vector<string> fileFullNames;
	GetFilesInDir(db_Path, fileFullNames,true);
	logger.log("等待替换的文件: ");
	for (size_t i = 0; i < fileFullNames.size(); i++)
	{
		logger.log(fileFullNames[i].substr(db_Path.length()));
	}
	
	if (fileFullNames.size() == 0)
	{
		cout << "ERROR: 无法找到ToBeCompressed文件夹" << endl;
		return false;
	}else{
		cout << "找到" << fileFullNames.size() << "个文件" << endl;
	}

	//system("pause");

	for (size_t i = 0; i < fileFullNames.size(); i++)//init resFiles
	{
		FILEINFO dbFile;
		dbFile.fullName = fileFullNames[i];
		//提取相对于db_Path的文件路径，不包括头部的斜线，并去除开头的下划线
		string relativePath = fileFullNames[i].substr(db_Path.length());
		if (!relativePath.empty() && relativePath[0] == '\\') {
			relativePath = relativePath.substr(1);
		}
		dbFile.nameWithDir = relativePath;
		dbFile.fileName = GetFileNameFromFullName(fileFullNames[i]);
		resFiles.push_back(dbFile);
	}
	return true;
}


void InsertSort(SORT_PARAM* arr, int size)//排列。大致原理是将一个新的数据插入已经排列好的列表里，所以从第二项开始，第一项看作是一个已经排列的列表。第三项插入以前两项排列好的列表，以此类推
{
	SORT_PARAM temp;
	for (int k = 1; k < size; k++)
	{
		temp = arr[k];
		int j = k - 1;
		while (j >= 0 && temp.offset <= arr[j].offset)
		{
			arr[j + 1] = arr[j];
			j = j - 1;
		}
		arr[j + 1] = temp;
	}
	return;
}


void GetFilesInDir(string path, vector<string>& file, bool recursive = true)
{
	Logger logger;
	intptr_t file_handle = 0;
	struct _finddata_t file_info;
	string temp;
	
	// 用于记录已添加的文件名，检测重复
	map<string, vector<string>> fileNameMap; // key: 文件名, value: 完整路径列表
	
	if ((file_handle = _findfirst(temp.assign(path).append("\\*").c_str(), &file_info)) != -1)
	{
		do 
		{
			// 跳过 "." 和 ".." 目录
			if (strcmp(file_info.name, ".") == 0 || strcmp(file_info.name, "..") == 0)
				continue;

			string fullPath = temp.assign(path).append("\\").append(file_info.name);
			
			if (file_info.attrib & _A_SUBDIR) 
			{
				// 是子目录，递归处理
				if (recursive) {
					GetFilesInDir(fullPath, file, recursive);
				}
			}
			else if (file_info.size != 0)
			{
				// 获取不包含路径的文件名
				string fileName = string(file_info.name);
				
				// 记录文件信息
				fileNameMap[fileName].push_back(fullPath);
				
				// 如果是该文件名的第一个文件，直接添加
				if (fileNameMap[fileName].size() == 1) 
				{
					//cout << "添加文件: " << fullPath << endl;
					file.push_back(fullPath);
				}
				else 
				{
					logger.log("警告: 发现重名文件:");
					logger.log("  当前文件: " + fullPath);
					logger.log("  之前已添加: " + fileNameMap[fileName][0]);
					logger.log("  将使用第一个发现的文件");
				}
			}
		} while (_findnext(file_handle, &file_info) == 0);
		
		_findclose(file_handle);
	}
	
	// 如果是根目录且没有找到任何文件，输出警告
	if (file.empty() && path == path.substr(0, path.find_last_of("\\"))) 
	{
		cout << "警告: 根目录下没有直接的文件，只有子文件夹" << endl;
	}
}

void GetOneFileInDir(string path, string& file)
{
	intptr_t file_handle = 0;
	struct _finddata_t file_info;
	string temp;
	temp.assign(path).append("\\*.*");
	if ((file_handle = _findfirst(temp.c_str(), &file_info)) != -1)
	{
		if (file_info.size != 0) 
		{
			file = temp.assign(path).append("\\").append(file_info.name);
			_findclose(file_handle);
			return;
		}
		else 
		{
			while (_findnext(file_handle, &file_info) != -1)
			{
				if (file_info.size != 0)
				{
					file = temp.assign(path).append("\\").append(file_info.name);
					_findclose(file_handle);
					return;
				}
			}
		}
	}
	_findclose(file_handle);
	file.clear();
}
string GetFileNameFromFullName(string fullName)//逻辑就是从后往前搜第一个\，然后把包括这个\和前面的字符全部删除
{
	int index = fullName.rfind("\\");

	return fullName.erase(0, index + 1);
}
DWORD GetFileSize(string fullName) 
{
	intptr_t file_handle = 0;
	struct _finddata_t file_info;
	if ((file_handle = _findfirst(fullName.c_str(), &file_info)) != -1) 
	{
		_findclose(file_handle);
		return file_info.size;
	}
	return 0;
}

void CompressData(string fullName,BYTE* inputBuffer,BYTE* outputBuffer, DWORD& in_len, DWORD& out_len)
{
	ifstream inputFile;
	inputFile.open(fullName, ios_base::binary);
	int fileSize = GetFileSizeBnry(inputFile);
	CopyFile2BufferBnry(inputBuffer, inputFile, 0, -1);
	inputFile.close();
	int r;
	lzo_uint outlength;
	in_len = fileSize;
	r = lzo1x_1_compress(inputBuffer, in_len, outputBuffer,  &outlength, wrkmem);
	if (r == LZO_E_OK)
	{
		out_len = outlength;
	}
	else
	{
		/* this should NEVER happen */
		logger.log("压缩失败:" + toHexString(r));
		out_len = 0;
	}
	return;
}